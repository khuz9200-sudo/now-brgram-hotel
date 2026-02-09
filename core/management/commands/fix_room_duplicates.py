"""Fix duplicated rooms in DB.

Why this exists:
- Some databases may contain duplicate `core_room` rows with the same
  (building_id, room_number).
- This breaks dashboard display and can cause wrong room selection.

What this command does:
1) Finds duplicates per (building, room_number)
2) Chooses a canonical room (prefers one with active reservations)
3) Moves reservations from duplicates to the canonical room
4) Deletes the now-unreferenced duplicate rooms

Usage:
  python manage.py fix_room_duplicates            # dry-run
  python manage.py fix_room_duplicates --apply    # apply (with DB backup)
  python manage.py fix_room_duplicates --apply --ensure-unique-index
"""

from __future__ import annotations

import re
import shutil
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection, transaction
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError

from core.models import Room
from reservations.models import Reservation


_SAFE_INDEX_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _backup_sqlite_db(stdout) -> Path | None:
    db_name = settings.DATABASES.get('default', {}).get('NAME')
    if not db_name:
        stdout.write("! Could not determine DATABASES['default']['NAME']; skipping backup")
        return None

    src = Path(db_name)
    if not src.exists():
        stdout.write(f"! DB file not found at: {src}; skipping backup")
        return None

    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    dst = src.with_suffix(src.suffix + f".bak_{ts}")
    shutil.copy2(src, dst)
    stdout.write(f"✓ DB backup created: {dst}")
    return dst


def _ensure_unique_index(index_name: str) -> None:
    if not _SAFE_INDEX_RE.match(index_name):
        raise ValueError(f"Unsafe index name: {index_name!r}")

    with connection.cursor() as cur:
        cur.execute(
            f"CREATE UNIQUE INDEX IF NOT EXISTS {index_name} "
            "ON core_room(building_id, room_number);"
        )


class Command(BaseCommand):
    help = 'Deduplicate rooms (building, room_number) and move reservations safely.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--apply',
            action='store_true',
            help='Apply changes (default is dry-run).',
        )
        parser.add_argument(
            '--no-backup',
            action='store_true',
            help='Skip sqlite DB backup when applying changes.',
        )
        parser.add_argument(
            '--ensure-unique-index',
            action='store_true',
            help='After dedupe, create a DB-level unique index on (building_id, room_number).',
        )
        parser.add_argument(
            '--index-name',
            default='core_room_building_room_number_uniq',
            help='Unique index name when using --ensure-unique-index.',
        )

    def handle(self, *args, **options):
        apply_changes: bool = bool(options['apply'])
        ensure_index: bool = bool(options['ensure_unique_index'])
        index_name: str = str(options['index_name'])

        duplicates = (
            Room.objects
            .values('building_id', 'room_number')
            .annotate(c=Count('id'))
            .filter(c__gt=1)
            .order_by('building_id', 'room_number')
        )

        total_groups = duplicates.count()
        if total_groups == 0:
            self.stdout.write(self.style.SUCCESS('✓ No duplicated rooms found.'))
            if ensure_index:
                _ensure_unique_index(index_name)
                self.stdout.write(self.style.SUCCESS(f'✓ Ensured unique index: {index_name}'))
            return

        self.stdout.write(self.style.WARNING(f'Found {total_groups} duplicated (building, room_number) groups.'))

        # Build a plan summary first
        planned_room_deletes = 0
        planned_reservation_moves = 0
        plans: list[dict] = []

        for row in duplicates:
            building_id = row['building_id']
            room_number = row['room_number']

            rooms = (
                Room.objects
                .filter(building_id=building_id, room_number=room_number)
                .annotate(
                    active_res=Count(
                        'reservations',
                        filter=Q(reservations__check_out__isnull=True),
                        distinct=True,
                    ),
                    total_res=Count('reservations', distinct=True),
                )
                .order_by('-active_res', '-total_res', 'id')
            )
            canonical = rooms.first()
            dupes = list(rooms[1:])

            dupe_ids = [r.id for r in dupes]
            move_count = Reservation.objects.filter(room_id__in=dupe_ids).count() if dupe_ids else 0

            plans.append(
                {
                    'building_id': building_id,
                    'room_number': room_number,
                    'canonical_id': canonical.id if canonical else None,
                    'dupe_ids': dupe_ids,
                    'move_count': move_count,
                    'canonical_active_res': getattr(canonical, 'active_res', 0) if canonical else 0,
                    'canonical_total_res': getattr(canonical, 'total_res', 0) if canonical else 0,
                }
            )
            planned_room_deletes += len(dupe_ids)
            planned_reservation_moves += move_count

        self.stdout.write(
            self.style.WARNING(
                f'Plan: move {planned_reservation_moves} reservations, delete {planned_room_deletes} duplicate rooms.'
            )
        )

        # Print first few groups (avoid huge output)
        preview = plans[:20]
        for p in preview:
            self.stdout.write(
                f"- building_id={p['building_id']} room={p['room_number']} "
                f"keep={p['canonical_id']} (active={p['canonical_active_res']}, total={p['canonical_total_res']}), "
                f"merge={p['dupe_ids']} (moves={p['move_count']})"
            )
        if len(plans) > len(preview):
            self.stdout.write(f"... ({len(plans) - len(preview)} more groups)")

        if not apply_changes:
            self.stdout.write(self.style.WARNING('Dry-run only. Re-run with --apply to execute.'))
            self.stdout.write(
                'After applying, run migrations to enforce uniqueness, or use --ensure-unique-index.'
            )
            return

        if not options['no_backup']:
            _backup_sqlite_db(self.stdout)

        with transaction.atomic():
            for p in plans:
                canonical_id = p['canonical_id']
                dupe_ids = p['dupe_ids']
                if not canonical_id or not dupe_ids:
                    continue

                # Move reservations
                Reservation.objects.filter(room_id__in=dupe_ids).update(room_id=canonical_id)

                # Delete duplicates
                try:
                    Room.objects.filter(id__in=dupe_ids).delete()
                except ProtectedError as e:
                    raise ProtectedError(
                        f"Room duplicates could not be deleted for building_id={p['building_id']} "
                        f"room={p['room_number']} (canonical={canonical_id}, dupes={dupe_ids}). "
                        "There are still protected related objects.",
                        e.protected_objects,
                    )

        remaining = (
            Room.objects
            .values('building_id', 'room_number')
            .annotate(c=Count('id'))
            .filter(c__gt=1)
            .count()
        )

        if remaining:
            self.stdout.write(self.style.ERROR(f'✗ Still found {remaining} duplicated groups after apply.'))
        else:
            self.stdout.write(self.style.SUCCESS('✓ Dedupe complete. No duplicated groups remain.'))

        if ensure_index:
            _ensure_unique_index(index_name)
            self.stdout.write(self.style.SUCCESS(f'✓ Ensured unique index: {index_name}'))
