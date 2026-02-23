import shutil
import os
import time
from datetime import datetime
import schedule
import logging
import io
import sys

# تعيين ترميز UTF-8 للإخراج
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
if sys.stderr.encoding != 'utf-8':
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# إعداد السجل
log_file = os.path.expanduser("~/backup_log.txt")
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

def backup_database():
    """
    نسخ احتياطية من قاعدة البيانات إلى قرص الفلاش D
    """
    try:
        # مسار قاعدة البيانات الحالية
        source = r"c:\Users\HP\Desktop\now brgram hotel\db.sqlite3"
        
        # مسار القرص الفلاش D
        usb_path = "D:\\"
        
        # التحقق من وجود قرص الفلاش
        if not os.path.exists(usb_path):
            logging.error(f"❌ قرص الفلاش D غير متصل!")
            return False
        
        # إنشاء مجلد للنسخ الاحتياطية إذا لم يكن موجوداً
        backup_folder = os.path.join(usb_path, "hotel_backups")
        if not os.path.exists(backup_folder):
            os.makedirs(backup_folder)
            logging.info(f"✅ تم إنشاء مجلد النسخ الاحتياطية: {backup_folder}")
        
        # إنشاء اسم الملف بالتاريخ والوقت
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        destination = os.path.join(backup_folder, f"db_backup_{timestamp}.sqlite3")
        
        # نسخ الملف
        shutil.copy2(source, destination)
        
        file_size = os.path.getsize(destination) / (1024 * 1024)  # حجم بالميجابايت
        logging.info(f"✅ تم النسخ الاحتياطي بنجاح!")
        logging.info(f"   المصدر: {source}")
        logging.info(f"   الوجهة: {destination}")
        logging.info(f"   الحجم: {file_size:.2f} MB")
        
        # تنظيف النسخ القديمة (الاحتفاظ بآخر 48 ساعة ~50 نسخة)
        cleanup_old_backups(backup_folder)
        
        return True
        
    except Exception as e:
        logging.error(f"❌ خطأ في النسخ الاحتياطي: {str(e)}")
        return False

def cleanup_old_backups(backup_folder, keep_count=50):
    """
    حذف النسخ الاحتياطية القديمة، الاحتفاظ بآخر keep_count نسخة
    """
    try:
        files = sorted(
            [f for f in os.listdir(backup_folder) if f.endswith('.sqlite3')],
            key=lambda x: os.path.getmtime(os.path.join(backup_folder, x)),
            reverse=True
        )
        
        if len(files) > keep_count:
            for old_file in files[keep_count:]:
                old_path = os.path.join(backup_folder, old_file)
                os.remove(old_path)
                logging.info(f"🗑️  تم حذف النسخة القديمة: {old_file}")
                
    except Exception as e:
        logging.error(f"خطأ في تنظيف النسخ القديمة: {str(e)}")

def start_scheduler():
    """
    بدء جدولة النسخ الاحتياطية كل ساعة
    """
    logging.info("=" * 60)
    logging.info("🚀 بدء خدمة النسخ الاحتياطية الساعية")
    logging.info("=" * 60)
    
    # جدولة النسخ الاحتياطية كل ساعة
    schedule.every(1).hours.do(backup_database)
    
    # تشغيل النسخة الأولى فوراً
    backup_database()
    
    # الحفاظ على الجدولة قيد التشغيل
    while True:
        schedule.run_pending()
        time.sleep(60)  # فحص الجدولة كل دقيقة

if __name__ == "__main__":
    try:
        if "--once" in sys.argv:
            ok = backup_database()
            sys.exit(0 if ok else 1)
        start_scheduler()
    except KeyboardInterrupt:
        logging.info("\n⏹️  تم إيقاف خدمة النسخ الاحتياطية")
