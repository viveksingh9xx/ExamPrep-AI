"""ExamPrep AI — Dynamic Streamlit application for exam paper and syllabus analysis."""

from __future__ import annotations

from pypdf import PdfReader
import streamlit as st

from analyzer import (
    analyze_topics,
    compute_unit_summaries,
    detect_years,
    find_repeated_and_priority_questions,
    parse_syllabus_units,
)
from pdf_report import create_pdf_report


def extract_uploaded_text(uploaded_file) -> str:
    """Extract plain text from an uploaded PDF or TXT file."""
    uploaded_file.seek(0)
    filename = uploaded_file.name.lower()

    if filename.endswith(".txt"):
        return uploaded_file.read().decode("utf-8", errors="replace").replace("\r", "")

    reader = PdfReader(uploaded_file)
    pages_text = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages_text).replace("\r", "")


st.set_page_config(
    page_title="ExamPrep AI",
    page_icon="🎓",
    layout="wide",
)

st.title("📚 ExamPrep AI")
st.sidebar.title("🎓 ExamPrep AI")
st.sidebar.caption("Smart Exam Preparation")
st.sidebar.divider()
st.sidebar.markdown("### Navigation")
st.sidebar.info("📊 Dashboard")
st.sidebar.info("📚 Syllabus Analysis")
st.sidebar.info("📄 Question Papers")
st.sidebar.info("🔁 Repeated Questions")
st.sidebar.info("📥 Download Reports")
st.sidebar.divider()
st.sidebar.caption("B.Tech CSE Minor Project")

st.markdown("## 📊 Dashboard Overview")
st.caption("Your exam preparation at a glance")

# Placeholder updated after files are parsed so metrics stay accurate.
dashboard_placeholder = st.empty()

st.subheader("Your Personal Exam Preparation Assistant 🎓")
st.markdown(
    """
Welcome to **ExamPrep AI** — a smart study assistant that analyses
your syllabus and previous-year question papers for **any subject**.

- Dynamically extract units and topics from your syllabus.
- Detect repeated and high-priority questions across previous papers.
- Estimate exam topic and unit priorities.
- Download your customized analysis report.
"""
)
st.divider()

# 1. Subject information
st.header("1. Enter Your Subject")
subject = st.text_input(
    "Subject Name",
    placeholder="Example: Operating Systems, DBMS, Computer Networks, DSA...",
)
if subject:
    st.success(f"Subject selected: {subject}")
st.divider()

# 2. Syllabus upload & dynamic unit detection
st.header("2. Upload Your Syllabus")
syllabus_file = st.file_uploader(
    "Choose your syllabus (PDF or TXT)",
    type=["pdf", "txt"],
)

syllabus_text = ""
syllabus_units = []
total_topics_count = 0

if syllabus_file is not None:
    syllabus_text = extract_uploaded_text(syllabus_file)
    syllabus_units = parse_syllabus_units(syllabus_text)
    total_topics_count = len(
        {topic.lower() for unit in syllabus_units for topic in unit.topics}
    )

    st.success("Syllabus uploaded and parsed successfully!")
    st.write(f"**Units detected:** {len(syllabus_units)} | **Topics extracted:** {total_topics_count}")

    if syllabus_units:
        st.write(
            "**Unit headings found:**",
            [f"{u.raw_label}: {u.title}" for u in syllabus_units],
        )

    with st.expander("View Extracted Syllabus Text"):
        st.text_area(
            "Syllabus Content",
            syllabus_text,
            height=200,
        )
st.divider()

# 3. Question papers upload
st.header("3. Upload Previous Year Question Papers")
question_files = st.file_uploader(
    "Choose previous year question papers (PDF or TXT)",
    type=["pdf", "txt"],
    accept_multiple_files=True,
)

papers_data: list[dict[str, str]] = []
if question_files:
    st.subheader("Extracted Question Paper Text")
    for file in question_files:
        paper_text = extract_uploaded_text(file)
        years = detect_years(f"{file.name} {paper_text[:400]}")
        primary_year = years[0] if years else ""
        papers_data.append(
            {
                "name": file.name,
                "year": primary_year,
                "years_all": ", ".join(years),
                "text": paper_text,
            }
        )
        with st.expander(f"📄 {file.name}" + (f" ({', '.join(years)})" if years else "")):
            st.text_area(
                f"Content of {file.name}",
                paper_text,
                height=180,
                key=f"paper_{file.name}",
            )

# Populate dashboard metrics dynamically with real counts
with dashboard_placeholder.container():
    col1, col2, col3 = st.columns(3, gap="large")
    with col1:
        st.metric("📄 Question Papers", len(papers_data))
    with col2:
        st.metric("📚 Syllabus Units", len(syllabus_units))
    with col3:
        st.metric("🎯 Topics Analysed", total_topics_count)

st.divider()

# 4. Run full dynamic analysis
if st.button("Analyse My Papers", type="primary"):
    if not subject.strip():
        st.warning("Please enter your subject name.")
    elif syllabus_file is None or not syllabus_text.strip():
        st.warning("Please upload a readable syllabus PDF or TXT file.")
    elif not papers_data:
        st.warning("Please upload at least one previous year question paper.")
    else:
        st.success(f"Analysing **{subject.strip()}** across {len(papers_data)} question paper(s)...")

        # Year-wise Paper Overview
        st.subheader("📅 Year-wise Question Paper Analysis")
        for paper in papers_data:
            year_display = paper["years_all"] if paper["years_all"] else "Year not detected (grouped by filename)"
            st.markdown(f"- **{paper['name']}** — Year: {year_display}")

        # Unit-wise Chapter & Topic Display (Dynamic!)
        st.subheader("📚 Unit-wise Chapter & Topic Analysis")
        for unit in syllabus_units:
            with st.expander(f"{unit.raw_label}: {unit.title} ({len(unit.topics)} topics)"):
                if unit.topics:
                    st.markdown("**Extracted Topics:** " + ", ".join(unit.topics))
                st.write(unit.content)

        # Repeated & High-Priority Questions (Directly from Uploaded Papers!)
        st.subheader("🔁 Repeated & Most Priority Questions")
        repeated_groups = find_repeated_and_priority_questions(papers_data, syllabus_units)
        actually_repeated = [g for g in repeated_groups if len(g.papers) > 1 or g.repeat_count > 1]

        if actually_repeated:
            st.success(f"Found {len(actually_repeated)} repeated question(s) across the uploaded papers!")
        else:
            st.info(
                "No identical/near-duplicate wording repeated across multiple papers; "
                "showing extracted questions ranked by priority and syllabus match."
            )

        if repeated_groups:
            for idx, group in enumerate(repeated_groups[:20], start=1):
                years_str = ", ".join(group.years) if group.years else ", ".join(group.papers)
                st.markdown(
                    f"**{idx}. {group.question}**  \n"
                    f"{group.priority_label} ({group.priority_score}/100) | "
                    f"Appeared **{group.repeat_count}x** in: `{years_str}` | "
                    f"Unit: *{group.matched_unit}*"
                )
        else:
            st.warning("Could not detect structured questions in the uploaded papers. Showing topic-level analysis below.")

        # Dynamic Topic Priority Score
        st.subheader("🏆 Final Exam Topic Priority Score")
        topic_results = analyze_topics(syllabus_units, papers_data)

        if topic_results:
            for item in topic_results:
                st.write(f"**{item.topic}** ({item.unit_title}): {item.score}/100 — {item.priority_label}")
                details = item.appeared_years if item.appeared_years else item.appeared_papers
                if details:
                    st.caption(f"Appeared in: {', '.join(details)} | Mentions: {item.mention_count}")

            st.subheader("📊 Exam Priority Score Dashboard")
            top_scored = topic_results[:15]
            st.bar_chart(
                {
                    "Topic": [item.topic for item in top_scored],
                    "Score": [item.score for item in top_scored],
                },
                x="Topic",
                y="Score",
            )

            st.subheader("📈 Topic Frequency Dashboard")
            by_freq = sorted(topic_results, key=lambda x: (-x.mention_count, x.topic.lower()))[:15]
            st.bar_chart(
                {
                    "Topic": [item.topic for item in by_freq],
                    "Mentions": [item.mention_count for item in by_freq],
                },
                x="Topic",
                y="Mentions",
            )
        else:
            st.info("No syllabus topics could be extracted for scoring.")

        # Unit-wise Topic Frequency
        st.subheader("📊 Unit-wise Topic Frequency")
        unit_summaries = compute_unit_summaries(syllabus_units, papers_data)
        for summary in unit_summaries:
            st.write(
                f"**{summary['unit_label']}:** {summary['mentions']} mentions — {summary['priority']}"
            )

        # Unit-wise Important Questions from Uploaded Papers
        st.subheader("🎯 Unit-wise Important Questions (From Uploaded Papers)")
        for unit in syllabus_units:
            unit_full_label = f"{unit.raw_label}: {unit.title}"
            unit_questions = [g for g in repeated_groups if g.matched_unit == unit_full_label]
            st.markdown(f"### {unit_full_label}")
            if unit_questions:
                for q in unit_questions:
                    st.write(f"• {q.question} ({q.priority_label}, {q.repeat_count}x)")
            else:
                st.caption("No direct questions matched this unit in the uploaded papers.")

        # Build Downloadable PDF Report
        report_lines = [
            f"EXAMPREP AI - {subject.strip().upper()} ANALYSIS REPORT",
            "",
            "REPEATED & PRIORITY QUESTIONS",
        ]
        for idx, group in enumerate(repeated_groups[:20], start=1):
            report_lines.append(
                f"{idx}. {group.question} [{group.priority_label} | {group.repeat_count}x | {group.matched_unit}]"
            )

        report_lines.extend(["", "TOPIC FREQUENCY & PRIORITY ANALYSIS"])
        for item in topic_results:
            report_lines.append(
                f"{item.topic}: {item.score}/100 ({item.mention_count} mentions) - {item.priority_label}"
            )

        report_lines.extend(["", "UNIT-WISE SUMMARY"])
        for summary in unit_summaries:
            report_lines.append(
                f"{summary['unit_label']}: {summary['mentions']} mentions - {summary['priority']}"
            )

        pdf_file = create_pdf_report(report_lines)
        safe_subject = "_".join(subject.strip().split()) or "Subject"

        st.download_button(
            label="📥 Download Analysis Report (PDF)",
            data=pdf_file,
            file_name=f"ExamPrep_AI_{safe_subject}_Report.pdf",
            mime="application/pdf",
        )

st.divider()
st.markdown("""
<div style="text-align:center; padding:20px;">
    <p><strong>Developed by:</strong> Vivek Singh</p>
    <p><strong>Team Members:</strong></p>
    <p>Vaidik Agrawal | Vedant Sharma | Arvind Manhotra</p>
    <p>Enrollment No: 0105CS241456</p>
    <p>B.Tech CSE | Minor Project</p>
</div>
""", unsafe_allow_html=True)
