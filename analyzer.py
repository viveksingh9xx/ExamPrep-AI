"""Dynamic syllabus, topic, and question-paper analysis for ExamPrep AI.

Works with any subject by extracting units, topics, keywords, and repeated
exam questions directly from uploaded syllabus and question paper documents.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from difflib import SequenceMatcher
import re
from typing import Iterable


# Matches unit/module headings across formats like:
# "Unit 1", "UNIT I", "UNIT-II", "Unit 1: Introduction", "Unit 1 – Introduction"
_UNIT_HEADER_RE = re.compile(
    r"^\s*(?:[-*•]\s*)?(?:UNIT|MODULE|CHAPTER)\s*[-:.]?\s*"
    r"(?P<num>(?:X(?:IX|IV|V?I{0,3})|IX|IV|V?I{1,3}|V|\d{1,2}))\b"
    r"(?:\s*[:.\-–—]\s*(?P<title_sep>.*)|\s+(?P<title_space>.*))?$",
    re.IGNORECASE,
)

# Inline fallback when PDF text extraction collapses newlines before UNIT headers.
_INLINE_UNIT_BREAK_RE = re.compile(
    r"(?<!\n)\s+(?=(?:UNIT|MODULE|CHAPTER)\s*[-:.]?\s*"
    r"(?:X(?:IX|IV|V?I{0,3})|IX|IV|V?I{1,3}|V|\d{1,2})\b(?:\s*[:.\-–—]|\s+[A-Z]))",
    re.IGNORECASE,
)

_NOISE_LINE_RE = re.compile(
    r"^(?:"
    r"b\.?\s*tech.*|"
    r"m\.?\s*tech.*|"
    r"b\.?\s*e\.?.*|"
    r"semester\s*[-:]?\s*[ivx0-9]+.*|"
    r"course\s*(?:code|outcomes?|objectives?).*|"
    r"co\s*[1-9]\b.*|"
    r"l\s*[-:]\s*t\s*[-:]\s*p.*|"
    r"(?:total\s+)?(?:contact\s+)?hours?\s*[:\-]?\s*\d+.*|"
    r"credits?\s*[:\-]?\s*\d+.*|"
    r"(?:text|reference)\s*books?.*|"
    r"page\s+\d+(?:\s+of\s+\d+)?|"
    r"syllabus\s*$"
    r")$",
    re.IGNORECASE,
)

_TRAILING_SECTION_RE = re.compile(
    r"\n\s*(?:text\s*books?|reference\s*books?|suggested\s*readings?|"
    r"course\s*outcomes?|b\.?\s*tech\s+cse.*)\s*:?.*$",
    re.IGNORECASE | re.DOTALL,
)

_GENERIC_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "between", "by", "can",
    "concept", "concepts", "define", "describe", "detail", "details",
    "differentiate", "discuss", "do", "does", "etc", "explain", "for",
    "from", "how", "in", "into", "is", "it", "its", "list", "method",
    "methods", "note", "notes", "of", "on", "or", "overview", "short",
    "state", "study", "the", "their", "them", "to", "types", "using",
    "various", "what", "when", "where", "which", "why", "with", "write",
}

_SYLLABUS_GENERIC_PHRASES = {
    "introduction",
    "overview",
    "basic concepts",
    "fundamentals",
    "applications",
    "advantages and disadvantages",
    "case study",
    "case studies",
    "examples",
    "summary",
    "conclusion",
}

_QUESTION_START_RE = re.compile(
    r"^\s*(?:"
    r"Q\.?\s*\d+[a-z]?\s*[.):\-]?\s*|"
    r"\d{1,2}\s*[.)]\s*|"
    r"\(?[a-h]\)\s+|"
    r"\(?[ivx]{1,4}\)\s+"
    r")",
    re.IGNORECASE,
)

_COMMAND_VERB_RE = re.compile(
    r"^(?:explain|define|describe|discuss|differentiate|compare|state|derive|"
    r"what\s+is|what\s+are|how\s+does|how\s+do|why\s+is|why\s+are|write|"
    r"list|enumerate|illustrate|prove|solve|evaluate|design|construct|"
    r"draw|calculate|find|mention|distinguish|justify|analyze|analyse)\b",
    re.IGNORECASE,
)

_MARKS_SUFFIX_RE = re.compile(
    r"(?:\s*[\[(]\s*\d+\s*(?:marks?|m|pts?)?\s*[\])]\s*|\s+\d+\s+marks?\s*)$",
    re.IGNORECASE,
)

_PAPER_HEADER_NOISE_RE = re.compile(
    r"^(?:"
    r"roll\s*no\.?.*|"
    r"time\s*[:\-].*|"
    r"max(?:imum)?\.?\s*marks?.*|"
    r"note\s*[:\-].*|"
    r"attempt\s+any.*|"
    r"section\s*[-–—]?\s*[a-d]\b.*|"
    r"part\s*[-–—]?\s*[a-d]\b.*|"
    r"page\s+\d+(?:\s+of\s+\d+)?|"
    r"or\s*|"
    r"p\.?\s*t\.?\s*o\.?|"
    r"-{3,}|_{3,}"
    r")$",
    re.IGNORECASE,
)


@dataclass
class SyllabusUnit:
    """Represents one parsed unit from a subject syllabus."""

    number: int
    raw_label: str
    title: str
    content: str
    topics: list[str] = field(default_factory=list)


@dataclass
class TopicAnalysis:
    """Priority and frequency metrics for a single syllabus topic."""

    topic: str
    unit_title: str
    keywords: list[str]
    appeared_papers: list[str]
    appeared_years: list[str]
    mention_count: int
    score: int
    priority_label: str


@dataclass
class RepeatedQuestionGroup:
    """A cluster of identical or similar questions across question papers."""

    question: str
    variants: list[str]
    papers: list[str]
    years: list[str]
    repeat_count: int
    matched_unit: str
    matched_topics: list[str]
    priority_score: int
    priority_label: str


def roman_to_int(token: str) -> int:
    """Convert a Roman numeral (or digit string) to an integer."""
    cleaned = token.strip().upper()
    if cleaned.isdigit():
        return int(cleaned)
    values = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    total = 0
    prev = 0
    for ch in reversed(cleaned):
        val = values.get(ch, 0)
        if val < prev:
            total -= val
        else:
            total += val
            prev = val
    return total


def normalize_text(text: str) -> str:
    """Normalize line endings and whitespace while preserving line breaks."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    return "\n".join(lines)


def _clean_unit_title(raw_title: str, fallback_num: int) -> tuple[str, str]:
    """Split an optional short title from inline topic text if needed."""
    cleaned = re.sub(r"\s*[\[(]\s*\d+\s*(?:hrs?|hours?|lectures?|l)\s*[\])]", "", raw_title, flags=re.IGNORECASE)
    cleaned = cleaned.strip(" :-–—.\t")
    if not cleaned:
        return f"Unit {fallback_num}", ""

    # If the heading line contains "Title: topic1, topic2..." or a very long list,
    # separate the concise unit title from the remaining topic content.
    if ":" in cleaned:
        head, tail = cleaned.split(":", 1)
        if 1 <= len(head.split()) <= 8:
            return head.strip(" :-–—."), tail.strip()

    if len(cleaned) > 70 and "," in cleaned:
        head, tail = cleaned.split(",", 1)
        if 1 <= len(head.split()) <= 8:
            return head.strip(" :-–—."), tail.strip()

    return cleaned, ""


def _parse_units_from_lines(lines: list[str]) -> list[SyllabusUnit]:
    """Scan normalized lines for unit headers and group content beneath them."""
    matches: list[tuple[int, int, str, str, str]] = []
    for idx, line in enumerate(lines):
        m = _UNIT_HEADER_RE.match(line)
        if not m:
            continue
        raw_num = m.group("num")
        num = roman_to_int(raw_num)
        if num <= 0:
            continue
        raw_title = (m.group("title_sep") or m.group("title_space") or "").strip()
        matches.append((idx, num, raw_num, line, raw_title))

    if not matches:
        return []

    units: list[SyllabusUnit] = []
    for pos, (line_idx, unit_num, raw_num, _full_line, raw_title) in enumerate(matches):
        next_idx = matches[pos + 1][0] if pos + 1 < len(matches) else len(lines)
        body_lines = [ln for ln in lines[line_idx + 1 : next_idx] if ln and not _NOISE_LINE_RE.match(ln)]

        title, leftover_content = _clean_unit_title(raw_title, unit_num)
        # If title was missing on the UNIT line itself (e.g. "UNIT I\nIntroduction to OS\n..."),
        # promote a concise first body line when appropriate.
        if title == f"Unit {unit_num}" and body_lines:
            candidate = body_lines[0]
            if len(candidate.split()) <= 7 and "," not in candidate and ";" not in candidate:
                title = candidate.strip(" :-–—.")
                body_lines = body_lines[1:]

        content_parts = ([leftover_content] if leftover_content else []) + body_lines
        content = "\n".join(content_parts).strip()
        content = _TRAILING_SECTION_RE.sub("", content).strip()

        units.append(
            SyllabusUnit(
                number=unit_num,
                raw_label=f"Unit {raw_num}",
                title=title,
                content=content,
            )
        )
    return units


def parse_syllabus_units(syllabus_text: str) -> list[SyllabusUnit]:
    """Detect syllabus units regardless of numbering or separator style.

    Supports formats such as:
    - Unit 1, Unit 2
    - UNIT I, UNIT II, UNIT-II
    - Unit 1: Introduction, Unit 1 – Introduction
    - Module 1, Chapter I
    Falls back to a single syllabus unit if no explicit unit headings exist.
    """
    normalized = normalize_text(syllabus_text)
    if not normalized.strip():
        return []

    lines = normalized.split("\n")
    units = _parse_units_from_lines(lines)

    # Fallback: PDF extraction sometimes merges multiple unit headings onto one line.
    if len(units) <= 1 and _INLINE_UNIT_BREAK_RE.search(normalized):
        broken = _INLINE_UNIT_BREAK_RE.sub("\n", normalized)
        broken_units = _parse_units_from_lines(broken.split("\n"))
        if len(broken_units) > len(units):
            units = broken_units

    if not units:
        cleaned_lines = [ln for ln in lines if ln and not _NOISE_LINE_RE.match(ln)]
        content = _TRAILING_SECTION_RE.sub("", "\n".join(cleaned_lines)).strip()
        units = [
            SyllabusUnit(
                number=1,
                raw_label="Unit 1",
                title="Complete Syllabus",
                content=content,
            )
        ]

    for unit in units:
        unit.topics = extract_topics_from_text(unit.content, unit_title=unit.title)

    return units


def _clean_topic_phrase(phrase: str) -> str:
    """Clean a candidate topic phrase extracted from syllabus text."""
    phrase = re.sub(r"^\s*[-*•·▪\d.)]+\s*", "", phrase)
    phrase = re.sub(r"\s*[\[(]\s*\d+\s*(?:hrs?|hours?|lectures?|l)\s*[\])]", "", phrase, flags=re.IGNORECASE)
    phrase = re.sub(r"\s+", " ", phrase).strip(" .,:;–—-\t")
    return phrase


def extract_topics_from_text(text: str, unit_title: str = "", max_topics: int = 18) -> list[str]:
    """Dynamically extract clean, subject-agnostic topics from syllabus unit text."""
    if not text.strip():
        return [unit_title] if unit_title and not unit_title.lower().startswith("unit ") else []

    # Expand parenthetical sub-lists like "Deadlocks (Prevention, Avoidance)"
    # into separate comma-separated items while keeping short acronym tags "(TCP)".
    expanded_parts: list[str] = []
    for raw_line in text.split("\n"):
        if not raw_line.strip() or _NOISE_LINE_RE.match(raw_line.strip()):
            continue
        # Replace "Topic (Sub1, Sub2)" with "Topic, Sub1, Sub2"
        line = re.sub(
            r"\(([^()]*,[^()]*)\)",
            lambda m: ", " + m.group(1),
            raw_line,
        )
        # Split on semicolons, commas, bullets, and colons
        for chunk in re.split(r"[;,\n•·▪]+|(?<!\w):\s*", line):
            # If chunk has " and " between two distinct concepts (each >= 2 words or capitalized)
            subchunks = re.split(r"\s+/\s+", chunk)
            expanded_parts.extend(subchunks)

    seen_lower: set[str] = set()
    topics: list[str] = []

    for part in expanded_parts:
        cleaned = _clean_topic_phrase(part)
        if not cleaned or len(cleaned) < 2:
            continue
        lower = cleaned.lower()
        if lower in _GENERIC_STOPWORDS or lower in _SYLLABUS_GENERIC_PHRASES:
            continue
        # Skip overly long prose sentences that aren't syllabus topic headings
        words = cleaned.split()
        if len(words) > 9:
            continue
        # Skip pure numeric or punctuation fragments
        if not re.search(r"[A-Za-z]", cleaned):
            continue
        if lower not in seen_lower:
            seen_lower.add(lower)
            topics.append(cleaned)
        if len(topics) >= max_topics:
            break

    if not topics and unit_title and not unit_title.lower().startswith("unit "):
        topics.append(unit_title)

    return topics


def build_keywords_for_topic(topic: str) -> list[str]:
    """Generate boundary-safe search keywords and aliases from a syllabus topic."""
    keywords: list[str] = []
    seen: set[str] = set()

    def _add(term: str) -> None:
        t = re.sub(r"\s+", " ", term).strip().lower()
        if len(t) < 2 or t in _GENERIC_STOPWORDS or t in seen:
            return
        seen.add(t)
        keywords.append(t)

    # Full topic without parentheticals + parenthetical acronym/terms separately
    paren_items = re.findall(r"\(([^()]+)\)", topic)
    base_topic = re.sub(r"\([^()]*\)", "", topic).strip()

    _add(base_topic)
    for p in paren_items:
        for sub in re.split(r"[,/]", p):
            _add(sub)

    # Split "X and Y" into individual concepts if each side is meaningful
    if " and " in base_topic.lower():
        for side in re.split(r"\band\b", base_topic, flags=re.IGNORECASE):
            _add(side)

    # Meaningful individual terms (>= 4 chars or uppercase acronyms like OS, IP, ER, SQL)
    for token in re.findall(r"[A-Za-z0-9+#-]+", base_topic):
        if token.isupper() and len(token) >= 2:
            _add(token)
        elif len(token) >= 5 and token.lower() not in _GENERIC_STOPWORDS:
            _add(token)

    return keywords


def _compile_keyword_pattern(keyword: str) -> re.Pattern[str]:
    """Compile a word-boundary regex for safe, exact keyword counting."""
    escaped = re.escape(keyword.lower())
    # Allow flexible whitespace inside multi-word keywords
    escaped = escaped.replace(r"\ ", r"\s+")
    return re.compile(rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])", re.IGNORECASE)


def count_keyword_occurrences(text: str, keywords: Iterable[str]) -> int:
    """Count non-overlapping boundary-safe occurrences of keywords in text."""
    total = 0
    for kw in keywords:
        pattern = _compile_keyword_pattern(kw)
        total += len(pattern.findall(text))
    return total


def detect_years(text: str) -> list[str]:
    """Extract sorted unique 4-digit exam years (1990-2099) from text/filename."""
    years = re.findall(r"\b(?:199\d|20\d{2})\b", text)
    return sorted(set(years))


def _priority_label_from_score(score: int) -> str:
    if score >= 70:
        return "🔴 High Priority"
    if score >= 40:
        return "🟡 Medium Priority"
    if score > 0:
        return "🟢 Low Priority"
    return "⚪ Not Detected"


def analyze_topics(
    units: list[SyllabusUnit],
    papers: list[dict[str, str]],
) -> list[TopicAnalysis]:
    """Score every dynamically extracted syllabus topic across uploaded papers.

    Each entry in `papers` must contain {"name": str, "year": str, "text": str}.
    """
    if not units or not papers:
        return []

    combined_text = "\n".join(p["text"] for p in papers)
    distinct_years = {p["year"] for p in papers if p.get("year")}
    use_years = len(distinct_years) > 0
    total_buckets = len(distinct_years) if use_years else len(papers)

    results: list[TopicAnalysis] = []
    seen_topics: set[str] = set()

    for unit in units:
        for topic in unit.topics:
            key = topic.lower()
            if key in seen_topics:
                continue
            seen_topics.add(key)

            keywords = build_keywords_for_topic(topic)
            if not keywords:
                continue

            appeared_papers: list[str] = []
            appeared_years_set: set[str] = set()
            for paper in papers:
                if count_keyword_occurrences(paper["text"], keywords) > 0:
                    appeared_papers.append(paper["name"])
                    if paper.get("year"):
                        appeared_years_set.add(paper["year"])

            mention_count = count_keyword_occurrences(combined_text, keywords)
            bucket_hits = len(appeared_years_set) if use_years else len(appeared_papers)

            coverage_score = (bucket_hits / total_buckets) * 60 if total_buckets > 0 else 0.0
            frequency_score = min(mention_count / 5.0, 1.0) * 40.0
            final_score = round(coverage_score + frequency_score)

            results.append(
                TopicAnalysis(
                    topic=topic,
                    unit_title=f"{unit.raw_label}: {unit.title}",
                    keywords=keywords,
                    appeared_papers=appeared_papers,
                    appeared_years=sorted(appeared_years_set),
                    mention_count=mention_count,
                    score=final_score,
                    priority_label=_priority_label_from_score(final_score),
                )
            )

    results.sort(key=lambda item: (-item.score, -item.mention_count, item.topic.lower()))
    return results


def extract_questions_from_paper(paper_text: str) -> list[str]:
    """Extract individual exam question statements from a question paper."""
    normalized = normalize_text(paper_text)
    if not normalized.strip():
        return []

    questions: list[str] = []
    current_parts: list[str] = []

    def _flush() -> None:
        if not current_parts:
            return
        joined = " ".join(current_parts).strip()
        joined = _MARKS_SUFFIX_RE.sub("", joined).strip()
        joined = re.sub(r"\s+", " ", joined).strip(" :-–—")
        current_parts.clear()
        if len(joined.split()) >= 4 and not _PAPER_HEADER_NOISE_RE.match(joined):
            questions.append(joined)

    for raw_line in normalized.split("\n"):
        line = raw_line.strip()
        if not line:
            _flush()
            continue
        if _PAPER_HEADER_NOISE_RE.match(line):
            _flush()
            continue

        is_numbered = bool(_QUESTION_START_RE.match(line))
        is_verb_start = bool(_COMMAND_VERB_RE.match(line))

        if is_numbered:
            _flush()
            cleaned = _QUESTION_START_RE.sub("", line).strip()
            if cleaned:
                current_parts.append(cleaned)
        elif is_verb_start and (not current_parts or current_parts[-1].endswith(("?", "."))):
            _flush()
            current_parts.append(line)
        else:
            if current_parts:
                current_parts.append(line)
            elif line.endswith("?"):
                current_parts.append(line)
                _flush()

    _flush()

    # Deduplicate exact duplicates within the same paper while preserving order
    unique_questions: list[str] = []
    seen: set[str] = set()
    for q in questions:
        norm = _normalize_question_for_compare(q)
        if norm and norm not in seen:
            seen.add(norm)
            unique_questions.append(q)
    return unique_questions


def _normalize_question_for_compare(question: str) -> str:
    """Normalize a question string for semantic similarity comparison."""
    text = question.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    tokens = [tok for tok in text.split() if tok not in _GENERIC_STOPWORDS]
    return " ".join(tokens)


def _question_similarity(q1_norm: str, q2_norm: str) -> float:
    """Compute combined token-Jaccard and sequence similarity between two questions."""
    if not q1_norm or not q2_norm:
        return 0.0
    if q1_norm == q2_norm:
        return 1.0
    tokens1 = set(q1_norm.split())
    tokens2 = set(q2_norm.split())
    if not tokens1 or not tokens2:
        return 0.0
    jaccard = len(tokens1 & tokens2) / len(tokens1 | tokens2)
    seq_ratio = SequenceMatcher(None, q1_norm, q2_norm).ratio()
    return 0.6 * jaccard + 0.4 * seq_ratio


def _match_question_to_unit(
    question: str,
    units: list[SyllabusUnit],
) -> tuple[str, list[str]]:
    """Map an exam question to the most relevant syllabus unit and topics."""
    best_unit = "General / Unmapped"
    best_topics: list[str] = []
    best_hits = 0

    for unit in units:
        unit_hits = 0
        matched_topics: list[str] = []
        for topic in unit.topics:
            kws = build_keywords_for_topic(topic)
            hits = count_keyword_occurrences(question, kws)
            if hits > 0:
                unit_hits += hits
                matched_topics.append(topic)

        if unit.title and not unit.title.lower().startswith("unit "):
            unit_hits += count_keyword_occurrences(question, build_keywords_for_topic(unit.title))

        if unit_hits > best_hits:
            best_hits = unit_hits
            best_unit = f"{unit.raw_label}: {unit.title}"
            best_topics = matched_topics

    return best_unit, best_topics


def find_repeated_and_priority_questions(
    papers: list[dict[str, str]],
    units: list[SyllabusUnit],
    similarity_threshold: float = 0.65,
) -> list[RepeatedQuestionGroup]:
    """Cluster similar questions across papers and rank by repetition & priority."""
    extracted: list[dict[str, str]] = []
    for paper in papers:
        for q in extract_questions_from_paper(paper["text"]):
            norm = _normalize_question_for_compare(q)
            if not norm:
                continue
            extracted.append(
                {
                    "text": q,
                    "norm": norm,
                    "paper": paper["name"],
                    "year": paper.get("year", ""),
                }
            )

    if not extracted:
        return []

    clusters: list[dict] = []
    for item in extracted:
        best_cluster = None
        best_sim = 0.0
        for cluster in clusters:
            sim = _question_similarity(item["norm"], cluster["anchor_norm"])
            if sim >= similarity_threshold and sim > best_sim:
                best_sim = sim
                best_cluster = cluster

        if best_cluster is not None:
            best_cluster["items"].append(item)
        else:
            clusters.append({"anchor_norm": item["norm"], "items": [item]})

    total_papers = max(len(papers), 1)
    groups: list[RepeatedQuestionGroup] = []

    for cluster in clusters:
        items = cluster["items"]
        variants = list(dict.fromkeys(it["text"] for it in items))
        # Use clearest/most descriptive wording as representative
        representative = max(variants, key=len)
        paper_names = list(dict.fromkeys(it["paper"] for it in items))
        years = sorted({it["year"] for it in items if it.get("year")})
        repeat_count = len(items)

        matched_unit, matched_topics = _match_question_to_unit(representative, units)

        # Priority score combines cross-paper repetition (75%) and syllabus alignment (25%)
        paper_ratio = len(paper_names) / total_papers
        repetition_score = paper_ratio * 75.0 if len(papers) > 1 else min(repeat_count / 2.0, 1.0) * 60.0
        syllabus_bonus = 25.0 if matched_unit != "General / Unmapped" else 10.0
        priority_score = min(100, round(repetition_score + syllabus_bonus))

        groups.append(
            RepeatedQuestionGroup(
                question=representative,
                variants=variants,
                papers=paper_names,
                years=years,
                repeat_count=repeat_count,
                matched_unit=matched_unit,
                matched_topics=matched_topics,
                priority_score=priority_score,
                priority_label=_priority_label_from_score(priority_score),
            )
        )

    groups.sort(
        key=lambda g: (
            -len(g.papers),
            -g.repeat_count,
            -g.priority_score,
            g.question.lower(),
        )
    )
    return groups


def compute_unit_summaries(
    units: list[SyllabusUnit],
    papers: list[dict[str, str]],
) -> list[dict]:
    """Aggregate paper mention counts and priority labels per syllabus unit."""
    combined_text = "\n".join(p["text"] for p in papers)
    summaries: list[dict] = []

    for unit in units:
        keywords: list[str] = []
        seen_kw: set[str] = set()
        for topic in unit.topics:
            for kw in build_keywords_for_topic(topic):
                if kw not in seen_kw:
                    seen_kw.add(kw)
                    keywords.append(kw)
        if unit.title and not unit.title.lower().startswith("unit "):
            for kw in build_keywords_for_topic(unit.title):
                if kw not in seen_kw:
                    seen_kw.add(kw)
                    keywords.append(kw)

        mentions = count_keyword_occurrences(combined_text, keywords)
        if mentions >= 5:
            priority = "🔴 High"
        elif mentions >= 3:
            priority = "🟡 Medium"
        elif mentions >= 1:
            priority = "🟢 Low"
        else:
            priority = "⚪ Not Found"

        summaries.append(
            {
                "unit_label": f"{unit.raw_label}: {unit.title}",
                "topic_count": len(unit.topics),
                "mentions": mentions,
                "priority": priority,
            }
        )
    return summaries
