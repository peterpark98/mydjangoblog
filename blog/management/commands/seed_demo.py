from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from blog.models import Category, Post, Comment


class Command(BaseCommand):
    help = '生成用于本地预览的示例分类、文章与评论数据（幂等可重复执行）。'

    def handle(self, *args, **options):
        author, created = User.objects.get_or_create(
            username='jiewen',
            defaults={'email': 'jiewen@example.com', 'is_staff': True, 'is_superuser': True},
        )
        if created:
            author.set_password('BlogDemo123!')
            author.save()
        author.profile.nickname = 'Jiewen'
        author.profile.bio = '热爱系统架构、Python 生态与极简产品设计，在这里记录思考与长文。'
        author.profile.location = '上海'
        author.profile.save()

        reader, r_created = User.objects.get_or_create(
            username='linxi',
            defaults={'email': 'linxi@example.com'},
        )
        if r_created:
            reader.set_password('ReaderDemo123!')
            reader.save()
        reader.profile.nickname = '林溪'
        reader.profile.bio = '前端与设计爱好者'
        reader.profile.save()

        cat_arch, _ = Category.objects.get_or_create(name='架构实践')
        cat_py, _ = Category.objects.get_or_create(name='Python 进阶')
        cat_life, _ = Category.objects.get_or_create(name='数字花园随笔')

        p1, p1_created = Post.objects.get_or_create(
            title='构建克制而优雅的现代个人博客：从信息架构到排版细节',
            author=author,
            defaults={
                'category': cat_arch,
                'status': 'published',
                'views': 128,
                'content': (
                    '<h2>为什么个人博客依然值得打磨</h2>'
                    '<p>在算法信息流高度碎片化的今天，独立个人博客依然是沉淀深度思考、建立长期知识索引的最佳载体。'
                    '优秀的阅读体验应当足够安静：克制的留白、恰当的行高与清晰的视觉层级，让读者专注于文字本身。</p>'
                    '<blockquote><p>好的设计尽可能少设计——删繁就简，回归内容与阅读节奏。</p></blockquote>'
                    '<h2>服务端安全与富文本清洗</h2>'
                    '<p>开放富文本创作时，除了前端编辑器约束外，服务端必须执行白名单 HTML 清洗，'
                    '既保留代码块、表格与排版表现力，又彻底杜绝恶意脚本注入：</p>'
                    '<pre><code class="language-python">import nh3\n\ndef sanitize_post(raw_html: str) -&gt; str:\n'
                    '    return nh3.clean(\n        raw_html,\n'
                    '        tags={"p", "h2", "h3", "pre", "code", "blockquote"},\n'
                    '        link_rel="noopener noreferrer",\n    )</code></pre>'
                    '<h3>响应式排版与双主题体验</h3>'
                    '<p>无论是午后暖纸色调的浅色模式，还是深夜沉浸阅读的深色石板主题，'
                    '统一的语义化 CSS 变量都能保证舒适的对比度与一致的交互质感。</p>'
                ),
            },
        )

        p2, _ = Post.objects.get_or_create(
            title='Django 5 查询性能优化实战：彻底告别递归 N+1 查询',
            author=author,
            defaults={
                'category': cat_py,
                'status': 'published',
                'views': 94,
                'content': (
                    '<h2>定位隐蔽的数据库性能瓶颈</h2>'
                    '<p>在嵌套评论树与全局侧边栏统计场景中，递归查询往往会在单次页面渲染中触发数十次额外 SQL。'
                    '通过 <code>select_related</code> 一次性加载关联模型并在内存中组装树结构，可将评论区查询稳定降至 1 次。</p>'
                    '<h2>使用 F 表达式消除并发计数竞态</h2>'
                    '<pre><code class="language-python">from django.db.models import F\n\n'
                    'Post.objects.filter(pk=post.pk).update(views=F("views") + 1)</code></pre>'
                ),
            },
        )

        Post.objects.get_or_create(
            title='周末阅读札记：慢思考与长期主义写作',
            author=author,
            defaults={
                'category': cat_life,
                'status': 'published',
                'views': 56,
                'content': (
                    '<p>把每周解决过的棘手问题、读完的一本好书整理成结构化笔记，一年之后回头看往往会有意想不到的收获。'
                    '写作不只是输出，更是倒逼自己厘清逻辑盲区的过程。</p>'
                ),
            },
        )

        if p1_created:
            c1 = Comment.objects.create(
                post=p1,
                user=reader,
                content='全新的暖纸浅色排版看着太舒服了，代码块折叠和自动生成的目录非常实用！',
            )
            Comment.objects.create(
                post=p1,
                user=author,
                parent=c1,
                content='谢谢喜欢！后续还会继续记录更多工程实践与设计细节。',
            )

        self.stdout.write(self.style.SUCCESS('示例数据已就绪（演示账号: jiewen / BlogDemo123!）。'))
