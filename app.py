import streamlit as st
from pypdf import PdfReader
from collections import Counter
import re
def create_pdf_report(report_text):
    buffer = BytesIO()

    doc = SimpleDocTemplate(buffer)
    content = []

    for line in report_text.split("\n"):
        content.append(Paragraph(line, style=None))
        content.append(Spacer(1, 8))

    doc.build(content)
    buffer.seek(0)

    return buffer
from io import BytesIO
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

st.set_page_config(
    page_title="ExamPrep AI",
    page_icon="🎓",
    layout="wide"
)

st.title("📚 ExamPrep AI")
st.sidebar.title("🎓 ExamPrep AI")
st.sidebar.caption("Smart Exam Preparation")

st.sidebar.divider()

st.sidebar.markdown("### Navigation")
st.sidebar.info("📊 Dashboard")
st.sidebar.info("📚 Syllabus Analysis")
st.sidebar.info("📄 Question Papers")
st.sidebar.info("📥 Download Reports")

st.sidebar.divider()
st.sidebar.caption("B.Tech CSE Minor Project")
st.markdown("## 📊 Dashboard Overview")
st.caption("Your exam preparation at a glance")


col1, col2, col3 = st.columns(3, gap="large")

with col1:
    st.metric("📄 Question Papers", len(question_files) if "question_files" in locals() and question_files else 0)

with col2:
    unit_count = 5

if "chapter_names" in locals():
    unit_count = len(chapter_names)

st.metric(
    "📚 Syllabus Units",
    unit_count
)
    

with col3:
    topic_count = 7

if "topics" in locals():
    topic_count = len(topics)

st.metric(
    "🎯 Topics Analysed",
    topic_count
)
st.subheader("Your Personal Exam Preparation Assistant 🎓")

st.markdown("""
Welcome to **ExamPrep AI** — a smart study assistant that analyses
your syllabus and previous-year question papers.

- Identify frequently repeated topics.
- Discover important units.
- Estimate exam topic priorities.
- Download your analysis report.
""")

st.write("Prepare smarter using your syllabus and previous year papers.")

st.divider()

# Subject information
st.header("1. Enter Your Subject")

subject = st.text_input(
    "Subject Name",
    placeholder="Example: Data Structures and Algorithms"
)

if subject:
    st.success(f"Subject selected: {subject}")
    st.divider()

st.header("2. Upload Your Syllabus")

syllabus_file = st.file_uploader(
    "Choose your syllabus PDF",
    type=["pdf"]
)
if syllabus_file is not None:
    syllabus_reader = PdfReader(syllabus_file)

    syllabus_text = ""

    for page in syllabus_reader.pages:
        syllabus_text += page.extract_text() or ""

    syllabus_text = syllabus_text.replace("\n", " ")

    units = re.split(
        r'UNIT[\s-]*[IVX0-9]+',
        syllabus_text,
        flags=re.IGNORECASE
    )

    st.write("Units detected:", len(units) - 1)

    st.write("Unit headings found:", re.findall(
        r'UNIT[\s-]*[IVX0-9]+',
        syllabus_text,
        flags=re.IGNORECASE
    ))
    st.success("Syllabus PDF uploaded and read successfully!")

    st.write("Extracted syllabus text:")

    st.text_area(
        "Syllabus Content",
        syllabus_text,
        height=200
    )
st.divider()

st.header("3. Upload Previous Year Question Papers")

question_files = st.file_uploader(
    "Choose previous year question papers",
    type=["pdf"],
    accept_multiple_files=True
)
paper_texts = []
if question_files:
    st.subheader("Extracted Question Paper Text")

    for file in question_files:
        file.seek(0)
        reader = PdfReader(file)

        paper_text = ""

        for page in reader.pages:
            paper_text += page.extract_text() or ""

        st.write(f"File: {file.name}")
        paper_texts.append(paper_text)

        st.text_area(
            f"Content of {file.name}",
            paper_text,
            height=200
        )
st.divider()
question_bank = {
    "Introduction": [
        "Explain the classification of data structures.",
        "Differentiate between linear and non-linear data structures.",
        "Explain time and space complexity.",
        "Explain Big O, Omega and Theta notations."
    ],

    "Stacks and Queues": [
        "What is a Stack? Explain its operations.",
        "Explain infix, prefix and postfix expressions.",
        "Explain stack implementation using arrays.",
        "What is a Circular Queue? Explain its operations.",
        "Differentiate between a Linear Queue and Priority Queue."
    ],

    "Trees": [
        "What is a Binary Search Tree? Explain its operations.",
        "Explain inorder, preorder and postorder traversal.",
        "Explain AVL trees and their rotations.",
        "Differentiate between B-tree and B+ tree."
    ],

    "Graphs": [
        "Explain graph terminology.",
        "Explain Breadth First Search (BFS).",
        "Explain Depth First Search (DFS).",
        "Differentiate between BFS and DFS.",
        "Explain minimum spanning trees."
    ],

    "Searching and Sorting": [
        "Explain Linear Search and Binary Search.",
        "Explain Bubble Sort with an example.",
        "Explain Selection Sort and Insertion Sort.",
        "Explain Merge Sort and Quick Sort.",
        "Compare different sorting algorithms."
    ]
}
unit_keywords = {
    "Introduction": [
        "classification of data structures",
        "arrays",
        "strings",
        "time complexity",
        "space complexity",
        "asymptotic notations"
    ],

    "Stacks and Queues": [
        "stack",
        "infix",
        "prefix",
        "postfix",
        "queue",
        "circular queue",
        "priority queue"
    ],

    "Trees": [
        "binary tree",
        "binary search tree",
        "bst",
        "tree traversal",
        "inorder",
        "preorder",
        "postorder",
        "avl",
        "b-tree",
        "b+ tree"
    ],

    "Graphs": [
        "graph",
        "bfs",
        "breadth first search",
        "dfs",
        "depth first search",
        "minimum spanning tree",
        "shortest path"
    ],

    "Searching and Sorting": [
        "linear search",
        "binary search",
        "bubble sort",
        "selection sort",
        "insertion sort",
        "merge sort",
        "quick sort"
    ]
}
topics = {
    "Stack": ["stack"],
    "Queue": ["queue"],
    "Binary Search Tree": ["binary search tree", "bst"],
    "Tree Traversal": ["inorder", "preorder", "postorder"],
        "Graphs": [
        "graph",
        "bfs",
        "breadth first search",
        "dfs",
        "depth first search",
        "minimum spanning tree",
        "shortest path"
    ],
    "Sorting": ["sorting", "bubble sort", "merge sort", "quick sort"],
    "Searching": ["linear search", "binary search"]
}

if st.button("Analyse My Papers"):
    st.write("Starting analysis...")

    if not subject:
        st.warning("Please enter your subject name.")

    elif syllabus_file is None:
        st.warning("Please upload your syllabus.")

    elif not question_files:
        st.warning("Please upload previous year question papers.")
    else:
        combined_papers_text = " ".join(paper_texts).lower()
        st.subheader("📅 Year-wise Question Paper Analysis")

        for file, paper_text in zip(question_files, paper_texts):
            st.markdown(f"**{file.name}**")

            year_matches = re.findall(
                r'20\d{2}',
                file.name + " " + paper_text
            )

            if year_matches:
                st.write("Year:", ", ".join(sorted(set(year_matches))))
            else:
                st.write("Year could not be detected.")

        st.success("PDFs received! Starting topic analysis...")
                # UNIT-WISE CHAPTER DISPLAY
        st.subheader("📚 Unit-wise Chapter Analysis")

        unit_sections = re.split(
            r'\bUnit\s*[-:]?\s*([1-5])\s*[–—-]\s*',
            syllabus_text,
            flags=re.IGNORECASE
        )

        chapter_names = {
            1: "Introduction",
            2: "Stacks and Queues",
            3: "Trees",
            4: "Graphs",
            5: "Searching and Sorting"
        }

        for index in range(1, len(unit_sections), 2):
            unit_number = int(unit_sections[index])
            unit_content = unit_sections[index + 1].strip()

            unit_content = re.sub(
                r'\s+B\.Tech CSE.*$',
                '',
                unit_content,
                flags=re.IGNORECASE
            )

            chapter = chapter_names[unit_number]

            with st.expander(f"Unit {unit_number}: {chapter}"):
                st.write(unit_content)
                        # REPEATED TOPIC DETECTION ACROSS EXAM YEARS
                # FINAL EXAM PRIORITY SCORE
        st.subheader("🏆 Final Exam Priority Score")
        score_data = []

        year_sections = re.split(
            r'Question Paper\s*[-–—]\s*(20\d{2})',
            combined_papers_text,
            flags=re.IGNORECASE
        )

        year_papers = {}

        for index in range(1, len(year_sections), 2):
            year = year_sections[index]
            paper_content = year_sections[index + 1]
            year_papers[year] = paper_content

        total_years = len(year_papers)

        for topic, keywords in topics.items():

            appeared_years = []

            for year, paper_content in year_papers.items():
                if any(
                    keyword.lower() in paper_content
                    for keyword in keywords
                ):
                    appeared_years.append(year)

            mention_count = sum(
                combined_papers_text.count(keyword.lower())
                for keyword in keywords
            )

            if total_years > 0:
                coverage_score = (
                    len(appeared_years) / total_years
                ) * 60
            else:
                coverage_score = 0

            frequency_score = min(mention_count / 5, 1) * 40

            final_score = round(
                coverage_score + frequency_score
            )
            score_data.append({
                "Topic": topic,
                "Score": final_score
            })

            if final_score >= 75:
                priority = "🔴 High Priority"
            elif final_score >= 45:
                priority = "🟡 Medium Priority"
            elif final_score > 0:
                priority = "🟢 Low Priority"
            else:
                priority = "Not Detected"

            st.write(
                f"**{topic}:** {final_score}/100 — {priority}"
            )

            if appeared_years:
                st.caption(
                    f"Appeared in: {', '.join(appeared_years)} "
                    f"| Mentions: {mention_count}"
                )
            st.subheader("📊 Exam Priority Score Dashboard")

        score_chart_data = {
            "Topic": [item["Topic"] for item in score_data],
            "Score": [item["Score"] for item in score_data]
        }

        st.bar_chart(
            score_chart_data,
            x="Topic",
            y="Score"
        )
                

        topic_counts = Counter()

        for topic, keywords in topics.items():
            for keyword in keywords:
                topic_counts[topic] += combined_papers_text.count(keyword)
        st.subheader("📊 Topic Frequency Analysis")

        sorted_topics = topic_counts.most_common()
        st.subheader("📈 Topic Frequency Dashboard")

        chart_data = {
            "Topic": [topic for topic, count in sorted_topics],
            "Mentions": [count for topic, count in sorted_topics]
        }

        st.bar_chart(
            chart_data,
            x="Topic",
            y="Mentions"
        )
        st.subheader("📊 Unit-wise Topic Frequency")

        for chapter, keywords in unit_keywords.items():
            unit_count = 0

            for keyword in keywords:
                unit_count += combined_papers_text.count(keyword.lower())

            if unit_count >= 5:
                priority = "🔴 High"
            elif unit_count >= 3:
                priority = "🟡 Medium"
            elif unit_count >= 1:
                priority = "🟢 Low"
            else:
                priority = "Not Found"

            st.write(
                f"**{chapter}:** {unit_count} mentions — {priority}"
            )

        st.subheader("🎯 Unit-wise Important Questions")

        for unit_number, chapter in chapter_names.items():
            st.markdown(f"### Unit {unit_number}: {chapter}")

            questions = question_bank.get(chapter, [])

            for question in questions:
                st.write("• " + question)

        for topic, count in sorted_topics:
            if count >= 5:
                priority = "High Priority 🔴"
            elif count >= 3:
                priority = "Medium Priority 🟡"
            elif count >= 1:
                priority = "Low Priority 🟢"
            else:
                priority = "Not Found"

            st.write(f"{topic}: {count} mentions — {priority}")
                    # PDF DOWNLOAD REPORT
        report_lines = [
            "EXAMPREP AI - EXAM ANALYSIS REPORT",
            "",
            "TOPIC FREQUENCY ANALYSIS"
        ]

        for topic, count in sorted_topics:
            report_lines.append(f"{topic}: {count} mentions")

        report_lines.append("")
        report_lines.append("UNIT-WISE TOPIC FREQUENCY")

        for chapter, keywords in unit_keywords.items():
            count = sum(
                combined_papers_text.count(k.lower())
                for k in keywords
            )
            report_lines.append(f"{chapter}: {count} mentions")

        report_lines.append("")
        report_lines.append("IMPORTANT QUESTIONS")

        for unit_number, chapter in chapter_names.items():
            report_lines.append(f"Unit {unit_number}: {chapter}")

            for question in question_bank.get(chapter, []):
                report_lines.append("- " + question)

        pdf_file = create_pdf_report("\n".join(report_lines))

        st.download_button(
            label="📥 Download Analysis Report (PDF)",
            data=pdf_file,
            file_name="ExamPrep_AI_Report.pdf",
            mime="application/pdf"
        )
        st.divider()

st.markdown(
    """
    <div style="text-align:center; padding:20px;">
        <h4>🎓 ExamPrep AI</h4>
        <p>Smart Exam Preparation Assistant</p>
        <p>Developed by: Vivek Singh</p>
        <p>Enrollment No: 456</p>
        <p>B.Tech CSE | Minor Project</p>
        <small>Built with Python and Streamlit</small>
    </div>
    """,
    unsafe_allow_html=True
)
                

        