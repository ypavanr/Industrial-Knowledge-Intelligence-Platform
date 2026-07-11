import io

from PIL import Image


def test_render_pages_single_image():
    from app.services.render_pages import render_pages

    img = Image.new("RGB", (100, 100), "white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")

    pages = render_pages("image/png", buf.getvalue())
    assert len(pages) == 1
    assert pages[0].size == (100, 100)


def test_render_pages_multi_page_pdf():
    import fitz

    from app.services.render_pages import render_pages

    doc = fitz.open()
    doc.new_page(width=200, height=200)
    doc.new_page(width=200, height=200)
    data = doc.tobytes()
    doc.close()

    pages = render_pages("application/pdf", data)
    assert len(pages) == 2


def test_render_pages_rejects_unsupported_mime():
    from app.services.render_pages import render_pages

    try:
        render_pages("application/zip", b"whatever")
        assert False, "expected ValueError"
    except ValueError:
        pass
