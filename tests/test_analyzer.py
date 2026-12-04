"""Unit tests for ExamPrep AI dynamic syllabus and question analysis."""

import unittest

from analyzer import (
    analyze_topics,
    compute_unit_summaries,
    count_keyword_occurrences,
    extract_questions_from_paper,
    find_repeated_and_priority_questions,
    parse_syllabus_units,
)


class TestUnitDetection(unittest.TestCase):
    def test_supports_roman_dashes_colons_and_endashes(self) -> None:
        syllabus = """
        UNIT I
        Introduction to Operating Systems, System Calls, Kernel

        UNIT-II: Process Management
        CPU Scheduling, FCFS, SJF, Round Robin, Context Switching

        Unit 3: Deadlocks and Synchronization
        Mutex, Semaphores, Banker's Algorithm

        Unit 4 – Memory Management
        Paging, Segmentation, Virtual Memory, Thrashing

        Unit 5 - File Systems
        Inodes, Directory Structure, Disk Scheduling
        """
        units = parse_syllabus_units(syllabus)
        self.assertEqual(len(units), 5)
        self.assertEqual([u.number for u in units], [1, 2, 3, 4, 5])
        self.assertEqual(units[1].title, "Process Management")
        self.assertEqual(units[2].title, "Deadlocks and Synchronization")
        self.assertEqual(units[3].title, "Memory Management")
        self.assertEqual(units[4].title, "File Systems")

    def test_inline_collapsed_pdf_units(self) -> None:
        syllabus = (
            "UNIT I: Introduction to DBMS: ER Model, Relational Algebra "
            "UNIT-II: Normalization: 1NF, 2NF, 3NF, BCNF "
            "Unit 3 – Transactions: ACID Properties, Concurrency Control"
        )
        units = parse_syllabus_units(syllabus)
        self.assertEqual(len(units), 3)
        self.assertEqual(units[0].title, "Introduction to DBMS")
        self.assertEqual(units[1].title, "Normalization")
        self.assertEqual(units[2].title, "Transactions")

    def test_fallback_when_no_unit_markers(self) -> None:
        syllabus = "OSI Model, TCP/IP, Routing Algorithms, Congestion Control, DNS, HTTP"
        units = parse_syllabus_units(syllabus)
        self.assertEqual(len(units), 1)
        self.assertEqual(units[0].title, "Complete Syllabus")
        self.assertIn("OSI Model", units[0].topics)
        self.assertIn("Routing Algorithms", units[0].topics)


class TestDynamicSubjectAnalysis(unittest.TestCase):
    def test_operating_systems_no_dsa_leakage(self) -> None:
        os_syllabus = """
        UNIT I: Introduction
        Operating System Services, System Calls, Microkernel

        UNIT-II: Process Scheduling
        CPU Scheduling, Round Robin, Priority Scheduling, Deadlock Avoidance (Banker's Algorithm)

        Unit 3 – Memory Management
        Paging, Segmentation, Virtual Memory, Page Replacement
        """
        papers = [
            {
                "name": "OS_2022.pdf",
                "year": "2022",
                "text": (
                    "Q1. Explain Banker's Algorithm for deadlock avoidance. [10 Marks]\n"
                    "Q2. Differentiate between Paging and Segmentation. [10 Marks]\n"
                    "Q3. Explain CPU Scheduling algorithms with Round Robin example.\n"
                ),
            },
            {
                "name": "OS_2023.pdf",
                "year": "2023",
                "text": (
                    "1. Describe Banker's algorithm for deadlock avoidance in detail. (10)\n"
                    "2. What is Virtual Memory? Explain Paging and Page Replacement.\n"
                    "3. Explain System Calls in Operating Systems.\n"
                ),
            },
        ]

        units = parse_syllabus_units(os_syllabus)
        topic_results = analyze_topics(units, papers)
        topic_names = {t.topic for t in topic_results}

        # Verify actual OS topics are extracted and NO DSA topics exist
        self.assertIn("Paging", topic_names)
        self.assertIn("Virtual Memory", topic_names)
        self.assertNotIn("Stack", topic_names)
        self.assertNotIn("Binary Search Tree", topic_names)

        # Banker's Algorithm / Deadlock Avoidance appeared in both 2022 and 2023
        deadlock_topic = next(t for t in topic_results if "Deadlock" in t.topic)
        self.assertEqual(deadlock_topic.appeared_years, ["2022", "2023"])
        self.assertGreaterEqual(deadlock_topic.score, 70)

        # Repeated questions detection
        repeated = find_repeated_and_priority_questions(papers, units)
        self.assertTrue(len(repeated) >= 1)
        top_q = repeated[0]
        self.assertIn("Banker", top_q.question)
        self.assertEqual(top_q.repeat_count, 2)
        self.assertEqual(top_q.years, ["2022", "2023"])

        # Unit summaries
        summaries = compute_unit_summaries(units, papers)
        self.assertEqual(len(summaries), 3)
        self.assertTrue(all(s["mentions"] > 0 for s in summaries))

    def test_word_boundary_prevents_false_substring_matches(self) -> None:
        text = "The host pipeline processes most requests fast."
        # "os" must not match "host"/"most", "ip" must not match "pipeline"
        self.assertEqual(count_keyword_occurrences(text, ["os", "ip"]), 0)
        self.assertEqual(count_keyword_occurrences("OS uses IP routing.", ["os", "ip"]), 2)

    def test_question_extraction_handles_multiline_and_marks(self) -> None:
        paper = """
        Roll No: 12345
        Time: 3 Hours
        Q1. Explain the ACID properties of a transaction
        with suitable examples. [10 Marks]
        Q2. Differentiate between 3NF and BCNF. (5)
        """
        questions = extract_questions_from_paper(paper)
        self.assertEqual(len(questions), 2)
        self.assertEqual(
            questions[0],
            "Explain the ACID properties of a transaction with suitable examples.",
        )
        self.assertEqual(questions[1], "Differentiate between 3NF and BCNF.")


if __name__ == "__main__":
    unittest.main()
