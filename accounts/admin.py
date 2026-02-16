"""
Admin configuration for accounts app
"""
from django.contrib import admin
from django import forms
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm
from django.contrib.auth.models import Permission
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from .models import User, AuditLog, GroupMeta
from django.contrib.auth.models import Group
from django.db import models
from .views import PERMISSION_LABELS

# Unregister standard Group admin
admin.site.unregister(Group)

class JSONPermissionsWidget(forms.CheckboxSelectMultiple):
    def render(self, name, value, attrs=None, renderer=None):
        if value is None:
            value = []
        if isinstance(value, dict):
            value = [k for k, v in value.items() if v]
            
        choices = PERMISSION_LABELS
        
        # Group permissions by module
        modules = {}
        # Define known actions to sort columns
        actions_map = {
            'view': 'عرض',
            'add': 'إضافة',
            'change': 'تعديل',
            'delete': 'حذف',
            'print': 'طباعة',
            'export': 'تصدير',
            'open': 'فتح',
        }
        
        # Process choices into modules using pattern action_module or special cases
        for key, label in choices:
            parts = key.split('_')
            action = parts[0]
            module = '_'.join(parts[1:])
            
            # Special case for template permissions
            if 'template' in key:
                module = 'templates'
                
            # Special case for core/settings
            if 'settings' in key:
                module = 'settings'
            if 'data' in key: # delete_data, export_data
                module = 'data'
            if 'dashboard' in key:
                module = 'dashboard'
                
            # Arabic Label extraction (everything after |)
            # label format: 'English | Arabic' or 'Arabic | English' ?? 
            # In views.py: 'عرض النزلاء | View Guests' -> Arabic first
            
            if module not in modules:
                modules[module] = []
            
            modules[module].append({
                'key': key,
                'action': action,
                'label': label,
                'checked': key in value
            })

        # Define module display names
        module_names = {
            'dashboard': 'لوحة التحكم | Dashboard',
            'guest': 'النزلاء | Guests',
            'room': 'الغرف | Rooms',
            'reservation': 'الحجوزات | Reservations',
            'invoice': 'الفواتير | Invoices',
            'expense': 'المصاريف | Expenses',
            'reports': 'التقارير | Reports',
            'settings': 'الإعدادات | Settings',
            'data': 'البيانات | Data',
            'templates': 'القوالب | Templates',
        }

        # Start Table
        output = [
            '<div class="permissions-table-container" style="overflow-x: auto; border: 1px solid #ced4da; border-radius: 5px; box-shadow: 0 2px 5px rgba(0,0,0,0.05);">',
            '<table style="width: 100%; border-collapse: collapse; background: #fff; font-family: system-ui, -apple-system, sans-serif; font-size: 13px;">',
            '<thead style="background: #f8f9fa; border-bottom: 2px solid #dee2e6;">',
            '<tr>',
            '<th style="padding: 12px; text-align: right; min-width: 150px;">القسم / Module</th>',
            '<th style="padding: 12px; text-align: center; width: 80px;">عرض<br>View</th>',
            '<th style="padding: 12px; text-align: center; width: 80px;">إضافة<br>Add</th>',
            '<th style="padding: 12px; text-align: center; width: 80px;">تعديل<br>Edit</th>',
            '<th style="padding: 12px; text-align: center; width: 80px;">حذف<br>Delete</th>',
            '<th style="padding: 12px; text-align: center; width: 100px;">أخرى<br>Other</th>',
            '</tr>',
            '</thead>',
            '<tbody>'
        ]
        
        # Order of modules to display
        module_order = ['dashboard', 'guest', 'room', 'reservation', 'invoice', 'expense', 'reports', 'settings', 'data', 'templates']
        
        for mod_key in module_order:
            if mod_key not in modules: 
                continue
                
            perms = modules[mod_key]
            row_perms = {'view': None, 'add': None, 'change': None, 'delete': None, 'other': []}
            
            for p in perms:
                if p['action'] in row_perms and p['action'] != 'other':
                    row_perms[p['action']] = p
                else:
                    if p['action'] in ['print', 'export', 'open']:
                        row_perms['other'].append(p)
                    # Fallback for mismatches
                    elif 'view' in p['key']: row_perms['view'] = p
                    elif 'add' in p['key']: row_perms['add'] = p
                    elif 'change' in p['key'] or 'edit' in p['key']: row_perms['change'] = p
                    elif 'delete' in p['key']: row_perms['delete'] = p
                    else: row_perms['other'].append(p)

            mod_display = module_names.get(mod_key, mod_key.title())
            
            output.append(f'<tr style="border-bottom: 1px solid #eee;">')
            output.append(f'<td style="padding: 12px; font-weight: 600; background: #fdfdfe;">{mod_display}</td>')
            
            # Helper to render checkbox
            def render_cb(p_obj):
                if not p_obj: return '<span style="color: #ccc;">-</span>'
                checked_str = 'checked' if p_obj['checked'] else ''
                cb_id = f"{attrs.get('id', name)}_{p_obj['key']}"
                return (f'<div style="text-align: center;">'
                        f'<input type="checkbox" name="{name}" value="{p_obj["key"]}" id="{cb_id}" {checked_str} '
                        f'style="transform: scale(1.3); cursor: pointer;" title="{p_obj["label"]}">'
                        f'</div>')

            output.append(f'<td style="padding: 8px;">{render_cb(row_perms["view"])}</td>')
            output.append(f'<td style="padding: 8px;">{render_cb(row_perms["add"])}</td>')
            output.append(f'<td style="padding: 8px;">{render_cb(row_perms["change"])}</td>')
            output.append(f'<td style="padding: 8px;">{render_cb(row_perms["delete"])}</td>')
            
            # Others column
            other_html = []
            for op in row_perms['other']:
                checked_str = 'checked' if op['checked'] else ''
                cb_id = f"{attrs.get('id', name)}_{op['key']}"
                # Short label for others
                short_label = op['key'].split('_')[0] # print, export
                other_html.append(
                    f'<div style="margin-bottom: 4px; font-size: 11px;">'
                    f'<input type="checkbox" name="{name}" value="{op["key"]}" id="{cb_id}" {checked_str}> '
                    f'<label for="{cb_id}">{short_label}</label>'
                    f'</div>'
                )
            output.append(f'<td style="padding: 8px;">{"".join(other_html)}</td>')
            
            output.append('</tr>')
            
        output.append('</tbody></table></div>')
        return mark_safe('\n'.join(output))

    def value_from_datadict(self, data, files, name):
        return data.getlist(name)

class GroupMetaForm(forms.ModelForm):
    permissions = forms.MultipleChoiceField(
        choices=PERMISSION_LABELS,
        widget=JSONPermissionsWidget,
        required=False,
        label=_('صلاحيات المجموعة (Group Permissions)')
    )

    class Meta:
        model = GroupMeta
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.permissions:
            perms = self.instance.permissions
            # Handle potential list storage (legacy) or dict
            if isinstance(perms, list):
                self.initial['permissions'] = perms
            elif isinstance(perms, dict):
                self.initial['permissions'] = [k for k, v in perms.items() if v]

    def save(self, commit=True):
        instance = super().save(commit=False)
        # Convert list of keys back to JSON dict {'key': True}
        selected_perms = self.cleaned_data.get('permissions', [])
        instance.permissions = {k: True for k in selected_perms}
        if commit:
            instance.save()
        return instance

# Custom Group Admin
class GroupMetaInline(admin.StackedInline):
    model = GroupMeta
    form = GroupMetaForm
    can_delete = False
    verbose_name_plural = 'Group Permissions'
    max_num = 1

@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    inlines = (GroupMetaInline,)
    # Hide standard permissions as we use JSON
    exclude = ('permissions',)


class UserAdminForm(UserChangeForm):
    permissions = forms.MultipleChoiceField(
        choices=PERMISSION_LABELS,
        widget=JSONPermissionsWidget,
        required=False,
        label=_('صلاحيات مخصصة (Custom Permissions)')
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.permissions:
            perms = self.instance.permissions
            if isinstance(perms, list):
                self.initial['permissions'] = perms
            elif isinstance(perms, dict):
                self.initial['permissions'] = [k for k, v in perms.items() if v]

    def save(self, commit=True):
        instance = super().save(commit=False)
        # Convert list of keys back to JSON dict {'key': True}
        selected_perms = self.cleaned_data.get('permissions', [])
        instance.permissions = {k: True for k in selected_perms}
        if commit:
            instance.save()
        return instance


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'role', 'language_preference', 'is_active', 'date_joined', 'change_password_button']
    list_filter = ['role', 'is_active', 'language_preference']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    
    fieldsets = (
        (None, {'fields': ('username',)}),
        (_('الصلاحيات / Permissions'), {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'permissions_summary')
        }),
        (_('التواريخ المهمة / Important dates'), {'fields': ('last_login', 'date_joined')}),
        (_('معلومات إضافية / Additional Info'), {
            'fields': ('role', 'language_preference', 'phone', 'permissions')
        }),
    )

    readonly_fields = ('last_login', 'date_joined', 'permissions_summary')
    form = UserAdminForm
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'password1', 'password2')
        }),
        (_('معلومات إضافية / Additional Info'), {
            'fields': ('role', 'language_preference', 'phone', 'permissions')
        }),
    )

    change_user_password_template = "admin/accounts/user/change_password_fixed.html"

    def permissions_summary(self, obj):
        """Display a summary of permissions from groups"""
        if not obj.pk:
            return "-"
            
        # Get permissions from groups
        group_perms = set()
        for group in obj.groups.all():
            if hasattr(group, 'groupmeta'):
                group_perms.update(group.groupmeta.permissions.keys())
        
        # Get user perms
        user_perms = set(obj.permissions.keys()) if obj.permissions else set()
        
        html = ['<div style="background: #f8f9fa; padding: 10px; border-radius: 4px; border: 1px solid #ddd;">']
        
        if group_perms:
            html.append('<strong>Inherited from Groups:</strong><ul style="margin-top: 5px; margin-bottom: 10px; padding-left: 20px;">')
            # Sort permissions for display
            for p in sorted(group_perms):
                html.append(f'<li style="color: #666;">{p}</li>')
            html.append('</ul>')
        else:
            html.append('<div style="color: #888; font-style: italic; margin-bottom: 10px;">No group permissions inherited</div>')
            
        html.append('<div style="color: #0c5460; background-color: #d1ecf1; padding: 8px; border-radius: 4px; font-size: 0.9em;">')
        html.append('<strong>Note:</strong> The table below is for adding <u>extra</u> permissions specific to this user only. Group permissions apply automatically.</div>')
        
        html.append('</div>')
        return mark_safe("".join(html))
    
    permissions_summary.short_description = _('ملخص الصلاحيات (Inherited Access)')

    def change_password_button(self, obj):
        return format_html(
            '<a class="button" href="/admin/accounts/user/{}/password/">{}</a>',
            obj.pk,
            _('Change password'),
        )

    change_password_button.short_description = _('Change password')


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'action', 'model_name', 'object_id', 'timestamp']
    list_filter = ['action', 'model_name', 'timestamp']
    search_fields = ['user__username', 'model_name']
    readonly_fields = ['user', 'action', 'model_name', 'object_id', 'changes', 'ip_address', 'timestamp']
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
