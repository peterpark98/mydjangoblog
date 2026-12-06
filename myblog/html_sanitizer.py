import nh3

ALLOWED_TAGS = {
    'p', 'br', 'hr',
    'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'strong', 'b', 'em', 'i', 'u', 's', 'del', 'mark', 'sub', 'sup',
    'blockquote', 'pre', 'code',
    'ul', 'ol', 'li',
    'a', 'img', 'figure', 'figcaption',
    'table', 'thead', 'tbody', 'tfoot', 'tr', 'th', 'td',
    'div', 'span',
}

ALLOWED_ATTRIBUTES = {
    '*': {'class', 'style'},
    'a': {'href', 'title', 'target'},
    'img': {'src', 'alt', 'title', 'width', 'height', 'loading'},
    'th': {'colspan', 'rowspan', 'scope'},
    'td': {'colspan', 'rowspan'},
    'ol': {'start', 'type'},
}

ALLOWED_STYLE_PROPERTIES = {
    'width', 'max-width', 'height', 'aspect-ratio',
    'text-align', 'float', 'margin', 'margin-left', 'margin-right',
}


def sanitize_rich_text(raw_html: str) -> str:
    """
    对 CKEditor 5 提交的富文本进行服务端白名单清洗，彻底防御存储型 XSS，
    同时保留代码块语言类名、表格、图片尺寸与对齐样式。
    """
    if not raw_html:
        return ''
    return nh3.clean(
        raw_html,
        tags=ALLOWED_TAGS,
        clean_content_tags={'script', 'style'},
        attributes=ALLOWED_ATTRIBUTES,
        filter_style_properties=ALLOWED_STYLE_PROPERTIES,
        url_schemes={'http', 'https', 'mailto'},
        link_rel='noopener noreferrer',
    )
