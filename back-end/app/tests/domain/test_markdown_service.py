"""Render de Markdown: bloques de código y avisos."""

from app.domain.services.markdown_service import MarkdownService


def test_bloque_de_codigo_se_restaura():
    html = MarkdownService().process_markdown("Antes\n\n```python\nprint('hola')\n```\n\nDespués").html
    assert '<code class="language-python">' in html
    assert "print(&#x27;hola&#x27;)" in html
    assert "codeblock-" not in html and "CODE" not in html


def test_codigo_igual_con_distinto_lenguaje():
    html = MarkdownService().process_markdown("```bash\nls\n```\n\n```text\nls\n```").html
    assert "language-bash" in html and "language-text" in html


def test_codigo_con_html_queda_escapado():
    html = MarkdownService().process_markdown("```html\n<script>alert(1)</script>\n```").html
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_aviso_sin_emoji():
    html = MarkdownService().process_markdown(":::warning Cuidado\nTexto\n:::").html
    assert 'class="callout callout-warning"' in html
    assert '<span class="callout-icon"></span>' in html
