"""
Image Compression Utility for Expeses Receipts
معالج ضغط الصور للفواتير
"""
import os
from PIL import Image
from io import BytesIO
from django.core.files.uploadedfile import InMemoryUploadedFile
import imghdr


class ImageCompressor:
    """
    ضغط الصور مع الحفاظ على الجودة
    """
    
    # Maximum file size in bytes (300 KB)
    MAX_FILE_SIZE = 300 * 1024  # 300 KB
    
    # Quality settings for JPEG
    JPEG_QUALITY = 75  # 0-100 (higher = better quality, larger file)
    
    # PNG optimization
    PNG_OPTIMIZATION = 9  # 0-9 (higher = more compression)
    
    @staticmethod
    def get_file_size_mb(file_size):
        """تحويل الحجم إلى MB"""
        return file_size / (1024 * 1024)
    
    @classmethod
    def compress_image(cls, uploaded_file, max_width=1920, max_height=1920):
        """
        ضغط الصورة والتحقق من الحد الأقصى
        ملاحظة: النظام سيقبل أي حجم وسيضغطه تلقائياً لـ 300 KB
        
        Args:
            uploaded_file: الملف المرفوع (أي حجم)
            max_width: أقصى عرض (بكسل)
            max_height: أقصى ارتفاع (بكسل)
            
        Returns:
            tuple: (compressed_file, original_size_mb, compressed_size_mb, was_compressed)
        """
        try:
            original_size = uploaded_file.size
            original_size_mb = cls.get_file_size_mb(original_size)
            
            # فتح الصورة
            img = Image.open(uploaded_file)
            
            # تحويل RGBA إلى RGB (للـ JPEG)
            if img.mode in ('RGBA', 'LA', 'P'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                img = background
            
            # تقليل حجم الصورة إذا لزم الأمر
            img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
            
            # حفظ الصورة المضغوطة
            output = BytesIO()
            
            # تحديد الصيغة والإعدادات
            if uploaded_file.content_type in ['image/jpeg', 'image/jpg'] or uploaded_file.name.lower().endswith(('.jpg', '.jpeg')):
                img_format = 'JPEG'
                save_kwargs = {
                    'format': 'JPEG',
                    'quality': cls.JPEG_QUALITY,
                    'optimize': True,
                }
            elif uploaded_file.content_type == 'image/png' or uploaded_file.name.lower().endswith('.png'):
                img_format = 'PNG'
                save_kwargs = {
                    'format': 'PNG',
                    'compress_level': cls.PNG_OPTIMIZATION,
                }
            else:
                # صيغة أخرى - حفظ كـ JPEG الافتراضي
                img_format = 'JPEG'
                save_kwargs = {
                    'format': 'JPEG',
                    'quality': cls.JPEG_QUALITY,
                    'optimize': True,
                }
            
            img.save(output, **save_kwargs)
            output.seek(0)
            
            compressed_size = output.getbuffer().nbytes
            compressed_size_mb = cls.get_file_size_mb(compressed_size)
            
            # ضغط متدرج حتى نصل للحد الأقصى 300 KB
            if compressed_size > cls.MAX_FILE_SIZE:
                # محاولة ضغط أكثر بتقليل الجودة
                if img_format == 'JPEG':
                    for quality in range(70, 30, -5):
                        output = BytesIO()
                        img.save(output, format='JPEG', quality=quality, optimize=True)
                        output.seek(0)
                        compressed_size = output.getbuffer().nbytes
                        compressed_size_mb = cls.get_file_size_mb(compressed_size)
                        
                        if compressed_size <= cls.MAX_FILE_SIZE:
                            break
                    
                    # إذا لم نتمكن بعد، تقليل حجم الصورة
                    if compressed_size > cls.MAX_FILE_SIZE:
                        dimensions = [1600, 1280, 1024, 800, 640, 512, 400, 320]
                        for dim in dimensions:
                            img_resized = img.copy()
                            img_resized.thumbnail((dim, dim), Image.Resampling.LANCZOS)
                            
                            for quality in range(85, 25, -5):
                                output = BytesIO()
                                img_resized.save(output, format='JPEG', quality=quality, optimize=True)
                                output.seek(0)
                                compressed_size = output.getbuffer().nbytes
                                compressed_size_mb = cls.get_file_size_mb(compressed_size)
                                
                                if compressed_size <= cls.MAX_FILE_SIZE:
                                    break
                            
                            if compressed_size <= cls.MAX_FILE_SIZE:
                                break
            
            # إنشاء ملف مرفوع
            file_name = cls._get_filename(uploaded_file.name, img_format)
            compressed_file = InMemoryUploadedFile(
                output,
                'ImageField',
                file_name,
                f'image/{img_format.lower()}',
                compressed_size,
                None
            )
            
            was_compressed = original_size > compressed_size
            
            return compressed_file, original_size_mb, compressed_size_mb, was_compressed
            
        except Exception as e:
            print(f"خطأ في ضغط الصورة | Image compression error: {str(e)}")
            return None, 0, 0, False
    
    @staticmethod
    def _get_filename(original_name, format_type):
        """إنشاء اسم ملف جديد"""
        name_without_ext = os.path.splitext(original_name)[0]
        ext = f'.{format_type.lower()}'
        if format_type == 'JPEG':
            ext = '.jpg'
        return f"{name_without_ext}{ext}"
    
    @staticmethod
    def compress_pdf(uploaded_file):
        """
        ضغط ملف PDF (إذا كان مثبت ghostscript)
        سيتم إضافته لاحقاً إذا لم يكن الحجم مشكلة
        """
        # للآن نتركه كما هو
        return uploaded_file


def get_compression_info_text(original_mb, compressed_mb):
    """
    الحصول على نص معلومات الضغط
    """
    reduction = ((original_mb - compressed_mb) / original_mb) * 100 if original_mb > 0 else 0
    
    return f"Original: {original_mb:.2f}MB → Compressed: {compressed_mb:.2f}MB (Saved: {reduction:.1f}%)"
