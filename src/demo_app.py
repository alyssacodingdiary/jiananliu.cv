"""
Minimal web demo for JD-driven resume tailoring experience.

Run:
  streamlit run src/demo_app.py
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path

import streamlit as st


@dataclass
class ParsedDocument:
    filename: str
    extension: str
    text: str
    parse_warning: str | None = None


def _read_txt_md(file_bytes: bytes) -> str:
    return file_bytes.decode("utf-8", errors="ignore").strip()


def _read_pdf(file_bytes: bytes) -> tuple[str, str | None]:
    try:
        from pypdf import PdfReader
    except Exception:
        return "", "缺少 pypdf 依赖，当前环境无法解析 PDF。"

    try:
        reader = PdfReader(io.BytesIO(file_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n".join(pages).strip()
        if not text:
            return "", "PDF 可读取但未提取到文本（可能是扫描件）。"
        return text, None
    except Exception as exc:
        return "", f"PDF 解析失败: {exc}"


def _read_docx(file_bytes: bytes) -> tuple[str, str | None]:
    try:
        import docx
    except Exception:
        return "", "缺少 python-docx 依赖，当前环境无法解析 DOCX。"

    try:
        document = docx.Document(io.BytesIO(file_bytes))
        text = "\n".join(p.text for p in document.paragraphs).strip()
        if not text:
            return "", "DOCX 可读取但未提取到段落文本。"
        return text, None
    except Exception as exc:
        return "", f"DOCX 解析失败: {exc}"


def parse_uploaded_file(uploaded_file) -> ParsedDocument:
    filename = uploaded_file.name
    extension = Path(filename).suffix.lower().replace(".", "")
    file_bytes = uploaded_file.getvalue()

    if extension in {"txt", "md"}:
        return ParsedDocument(filename=filename, extension=extension, text=_read_txt_md(file_bytes))
    if extension == "pdf":
        text, warning = _read_pdf(file_bytes)
        return ParsedDocument(filename=filename, extension=extension, text=text, parse_warning=warning)
    if extension == "docx":
        text, warning = _read_docx(file_bytes)
        return ParsedDocument(filename=filename, extension=extension, text=text, parse_warning=warning)

    return ParsedDocument(
        filename=filename,
        extension=extension,
        text="",
        parse_warning=f"不支持的文件类型: .{extension}",
    )


def simple_tailor(jd_text: str, cv_text: str) -> tuple[str, str]:
    jd_keywords = [line.strip("-• ").strip() for line in jd_text.splitlines() if line.strip()]
    jd_keywords = [k for k in jd_keywords if len(k) >= 3][:8]
    cv_lines = [line.strip() for line in cv_text.splitlines() if line.strip()]

    zh_lines = ["【基于 JD 的中文简历摘要（Demo）】"]
    en_lines = ["[JD-aligned English resume summary (Demo)]"]

    for i, keyword in enumerate(jd_keywords, start=1):
        evidence = cv_lines[i - 1] if i - 1 < len(cv_lines) else "（CV 中待补充对应证据）"
        zh_lines.append(f"{i}. 关键词：{keyword}；证据：{evidence}")
        en_lines.append(f"{i}. Keyword: {keyword}; Evidence: {evidence}")

    if not jd_keywords:
        zh_lines.append("未检测到清晰 JD 关键词，请检查 JD 内容。")
        en_lines.append("No clear JD keywords detected. Please review JD content.")

    return "\n".join(zh_lines), "\n".join(en_lines)


def main() -> None:
    st.set_page_config(page_title="JD Resume Tailor Demo", layout="wide")
    st.title("JD 驱动简历优化 - Web 上传体验 Demo")
    st.caption("上传 JD + CV（PDF/DOCX/TXT/MD）并立即看到解析与生成结果。")

    col1, col2 = st.columns(2)
    with col1:
        jd_file = st.file_uploader("上传 JD 文件", type=["pdf", "docx", "txt", "md"], key="jd")
    with col2:
        cv_file = st.file_uploader("上传 CV 文件", type=["pdf", "docx", "txt", "md"], key="cv")

    if st.button("开始生成（Demo）", type="primary"):
        if not jd_file or not cv_file:
            st.error("请先同时上传 JD 和 CV 文件。")
            return

        jd_doc = parse_uploaded_file(jd_file)
        cv_doc = parse_uploaded_file(cv_file)

        st.subheader("解析报告")
        st.json(
            {
                "jd": {
                    "filename": jd_doc.filename,
                    "extension": jd_doc.extension,
                    "chars": len(jd_doc.text),
                    "parse_warning": jd_doc.parse_warning,
                },
                "cv": {
                    "filename": cv_doc.filename,
                    "extension": cv_doc.extension,
                    "chars": len(cv_doc.text),
                    "parse_warning": cv_doc.parse_warning,
                },
            }
        )

        if jd_doc.parse_warning:
            st.warning(f"JD: {jd_doc.parse_warning}")
        if cv_doc.parse_warning:
            st.warning(f"CV: {cv_doc.parse_warning}")

        zh_resume, en_resume = simple_tailor(jd_doc.text, cv_doc.text)

        st.subheader("生成结果（Demo）")
        out1, out2 = st.columns(2)
        with out1:
            st.markdown("#### 中文")
            st.text_area("resume_zh", zh_resume, height=320)
        with out2:
            st.markdown("#### English")
            st.text_area("resume_en", en_resume, height=320)

        st.info("这是演示版本：用于验证上传与解析链路。下一步可接入你现有的 JD 映射、时间线校验和双语对齐逻辑。")


if __name__ == "__main__":
    main()
