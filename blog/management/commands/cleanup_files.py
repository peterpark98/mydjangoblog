import os
import re
import time
from urllib.parse import unquote
from django.core.management.base import BaseCommand
from django.conf import settings
from blog.models import Post
from accounts.models import Profile


class Command(BaseCommand):
    help = '扫描并清理 media 文件夹中未被引用的孤儿媒体文件。'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='列出将要被删除的文件，但实际上不执行删除操作。',
        )
        parser.add_argument(
            '--min-age-minutes',
            type=int,
            default=60,
            help='仅清理修改时间早于指定分钟数的文件，防止误删正在编辑未保存的新上传图片（默认 60 分钟，传 0 立即清理全部）。',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        min_age_seconds = max(0, options['min_age_minutes']) * 60
        now = time.time()

        self.stdout.write(self.style.NOTICE('=== 开始扫描媒体文件 ==='))

        referenced_files = set()

        for profile in Profile.objects.exclude(image__isnull=True).exclude(image__exact=''):
            if profile.image and 'default.jpg' not in profile.image.name:
                referenced_files.add(os.path.normpath(os.path.join(settings.MEDIA_ROOT, profile.image.name)))

        for post in Post.objects.exclude(image__isnull=True).exclude(image__exact=''):
            if post.image:
                referenced_files.add(os.path.normpath(os.path.join(settings.MEDIA_ROOT, post.image.name)))

        media_url = settings.MEDIA_URL
        img_pattern = re.compile(r'<img[^>]+src=["\'](' + re.escape(media_url) + r'[^"\']+)["\']')

        for post in Post.objects.all():
            found_urls = img_pattern.findall(post.content or '')
            for url in found_urls:
                relative_path = unquote(url[len(media_url):])
                file_path = os.path.join(settings.MEDIA_ROOT, relative_path)
                referenced_files.add(os.path.normpath(file_path))

        self.stdout.write(f'在数据库中找到了 {len(referenced_files)} 个被引用的文件。')

        files_on_disk = set()
        if os.path.isdir(settings.MEDIA_ROOT):
            for root, _, files in os.walk(settings.MEDIA_ROOT):
                for filename in files:
                    if 'default.jpg' in filename:
                        continue
                    full_path = os.path.normpath(os.path.join(root, filename))
                    if min_age_seconds > 0:
                        try:
                            if now - os.path.getmtime(full_path) < min_age_seconds:
                                continue
                        except OSError:
                            continue
                    files_on_disk.add(full_path)

        self.stdout.write(f'在 media 文件夹中找到了 {len(files_on_disk)} 个符合扫描条件的文件。')

        unreferenced_files = files_on_disk - referenced_files
        if not unreferenced_files:
            self.stdout.write(self.style.SUCCESS('恭喜！没有任何未被引用的孤儿文件。'))
            return

        self.stdout.write(self.style.WARNING(f'发现了 {len(unreferenced_files)} 个未被引用的文件：'))

        deleted_count = 0
        for file_path in sorted(unreferenced_files):
            relative_file_path = os.path.relpath(file_path, settings.MEDIA_ROOT)
            if dry_run:
                self.stdout.write(f'[演习模式] 将删除: {relative_file_path}')
            else:
                try:
                    os.remove(file_path)
                    deleted_count += 1
                    self.stdout.write(f'已删除: {relative_file_path}')
                except OSError as exc:
                    self.stdout.write(self.style.ERROR(f'删除失败 {relative_file_path}: {exc}'))

        if not dry_run and os.path.isdir(settings.MEDIA_ROOT):
            for root, dirs, files in os.walk(settings.MEDIA_ROOT, topdown=False):
                if not dirs and not files and os.path.normpath(root) != os.path.normpath(settings.MEDIA_ROOT):
                    try:
                        os.rmdir(root)
                    except OSError:
                        pass

        if dry_run:
            self.stdout.write(self.style.SUCCESS('\n演习完成，没有文件被实际删除。'))
        else:
            self.stdout.write(self.style.SUCCESS(f'\n清理完成！共删除了 {deleted_count} 个文件。'))
