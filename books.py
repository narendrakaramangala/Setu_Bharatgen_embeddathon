"""The textbooks: which files are read, and which topic each chapter belongs to.

Every PDF under a folder "*textbooks*" named "<medium> - Class NN - Mathematics Part N.pdf" is picked up by itself.
The medium is "Kannada medium", "English medium" or "Bilingual Kannada-English"; a single-volume book needs no "Part N".
A new book works without an entry in CHAPTERS: its problems get the topic "Unsorted" until its chapters are listed.
Chapters are grouped into shared topics by hand, and topics into meta-classes by hand in data/meta_classes.csv.
"""
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = re.compile(r"(Bilingual Kannada-English|Kannada medium|English medium) - Class (\d+) - Mathematics(?: Part (\d+))?\.pdf")
MEDIUM = {"Bilingual Kannada-English": "bilingual", "Kannada medium": "kannada", "English medium": "english"}
SKIP, UNSORTED = "", "Unsorted"  # SKIP: answer pages and cut-out sheets, which hold no problems


@dataclass(frozen=True)
class Book:
    path: Path
    medium: str
    cls: int
    part: int

    @property
    def key(self):
        return self.medium, self.cls, self.part

    def __str__(self):
        return f"Class {self.cls} Part {self.part}, {'bilingual' if self.medium == 'bilingual' else self.medium.title() + ' medium'}"


def find_books(root: Path = ROOT) -> list[Book]:
    """All textbooks, the bilingual ones first. Class 6 comes next because its problem numbers are used in the evaluations.
    English-medium books go last, so that adding them does not change any existing problem number."""
    books = []
    for path in root.glob("*textbooks*/**/*.pdf"):
        m = NAME.fullmatch(path.name)
        if not m:
            print(f"Ignored, the file name does not fit: {path.name}")
        else:
            books.append(Book(path, MEDIUM[m[1]], int(m[2]), int(m[3] or 1)))
    return sorted(books, key=lambda b: (b.medium == "english", b.medium != "bilingual", b.cls != 6, b.cls, b.part))


# (medium, class, part): [(first PDF page, chapter, topic)]. Bilingual names are the book's; the others are in English here.
CHAPTERS = {
    ("bilingual", 5, 1): [(15, "We the Travellers I", "Numbers and patterns"), (39, "Fractions", "Fractions"),
             (60, "Angles as Turns", "Angles and constructions"),
             (75, "We the Travellers II", "Adding and subtracting"), (99, "Far and Near", "Length, weight, capacity"),
             (117, "The Dairy Farm", "Multiplying and dividing"), (149, "Shapes and Patterns", "Shapes and symmetry")],
    ("bilingual", 5, 2): [(3, "Weight and Capacity", "Length, weight, capacity"), (25, "Coconut Farm", "Multiplying and dividing"),
             (50, "Symmetrical Designs", "Shapes and symmetry"), (60, "Grandmother's Quilt", "Perimeter and area"),
             (78, "Racing Seconds", "Time"), (90, "Animal Jumps", "Factors, multiples, primes"),
             (100, "Maps and Locations", "Maps"), (112, "Data Through Pictures", "Data")],
    ("kannada", 6, 1): [(17, "Patterns in Mathematics", "Numbers and patterns"), (27, "Lines and Angles", "Angles and constructions"),
             (69, "Number Play", "Numbers and patterns"), (88, "Data Handling and Presentation", "Data"),
             (119, "Prime Time", "Factors, multiples, primes")],
    ("kannada", 6, 2): [(5, "Perimeter and Area", "Perimeter and area"), (26, "Fractions", "Fractions"),
             (60, "Playing with Constructions", "Angles and constructions"), (89, "Symmetry", "Shapes and symmetry"),
             (113, "The Other Side of Zero", "Negative numbers")],
    ("kannada", 5, 1): [(11, "5-digit numbers", "Numbers and patterns"), (26, "Addition", "Adding and subtracting"),
                          (35, "Subtraction", "Adding and subtracting"),
                          (48, "Factors and Multiples", "Factors, multiples, primes"), (58, "Fractions", "Fractions"),
                          (79, "Angles", "Angles and constructions"),
                          (96, "Circles", "Triangles, quadrilaterals, circles"),
                          (105, "Length", "Length, weight, capacity"),
                          (114, "Perimeter and Area", "Perimeter and area"), (136, "Data", "Data"),
                          (154, "Answers", SKIP)],
    ("kannada", 5, 2): [(3, "Multiplication", "Multiplying and dividing"),
                          (10, "Division", "Multiplying and dividing"),
                          (23, "Mental Arithmetic", "Adding and subtracting"), (37, "Decimal Fractions", "Decimals"),
                          (53, "Money", "Adding and subtracting"),
                          (68, "Weight and Volume", "Length, weight, capacity"), (84, "Time", "Time"),
                          (96, "Symmetrical Shapes", "Shapes and symmetry"),
                          (107, "Three-dimensional Shapes", "Shapes and symmetry"),
                          (114, "Patterns", "Numbers and patterns"), (132, "Answers", SKIP)],
    ("kannada", 7, 1): [(17, "Large Numbers Around Us", "Numbers and patterns"),
                          (40, "Arithmetic Expressions", "Expressions and equations"),
                          (64, "A Peek Beyond the Point", "Decimals"),
                          (100, "Expressions using Letter-Numbers", "Expressions and equations"),
                          (132, "Parallel and Intersecting Lines", "Angles and constructions"),
                          (158, "Number Play", "Numbers and patterns"),
                          (183, "A Tale of Three Intersecting Lines", "Triangles, quadrilaterals, circles"),
                          (211, "Working with Fractions", "Fractions"), (239, "Cut-out sheets", SKIP)],
    ("kannada", 7, 2): [(3, "Geometric Twins", "Triangles, quadrilaterals, circles"),
                          (27, "Operations with Integers", "Negative numbers"),
                          (50, "Finding Common Ground", "Factors, multiples, primes"),
                          (72, "Another Peek Beyond the Point", "Decimals"), (106, "Connecting the Dots", "Data"),
                          (152, "Constructions and Tilings", "Angles and constructions"),
                          (181, "Finding the Unknown", "Expressions and equations"), (209, "Cut-out sheets", SKIP)],
    ("kannada", 8, 1): [(19, "A Square and A Cube", "Powers, roots, real numbers"),
                          (39, "Power Play", "Powers, roots, real numbers"),
                          (70, "A Story of Numbers", "Numbers and patterns"),
                          (104, "Quadrilaterals", "Triangles, quadrilaterals, circles"),
                          (135, "Number Play", "Numbers and patterns"),
                          (161, "We Distribute, Yet Things Multiply", "Expressions and equations"),
                          (185, "Proportional Reasoning 1", "Ratio and percentage")],
    ("kannada", 8, 2): [(3, "Fractions in Disguise", "Ratio and percentage"),
                          (42, "The Baudhayana-Pythagoras Theorem", "Triangles, quadrilaterals, circles"),
                          (67, "Proportional Reasoning 2", "Ratio and percentage"),
                          (85, "Exploring Some Geometric Themes", "Shapes and symmetry"),
                          (122, "Tales by Dots and Lines", "Data"),
                          (158, "Algebra Play", "Expressions and equations"), (173, "Area", "Perimeter and area"),
                          (204, "Cut-out sheets", SKIP)],
    ("kannada", 9, 1): [(11, "Number Systems", "Powers, roots, real numbers"),
                          (34, "Polynomials", "Expressions and equations"),
                          (53, "Coordinate Geometry", "Coordinate geometry"),
                          (65, "Linear Equations in Two Variables", "Expressions and equations"),
                          (71, "Introduction to Euclid's Geometry", "Angles and constructions"),
                          (81, "Lines and Angles", "Angles and constructions"),
                          (94, "Proofs in Mathematics", "Proofs and modelling"), (118, "Answers", SKIP)],
    ("kannada", 9, 2): [(3, "Triangles", "Triangles, quadrilaterals, circles"),
                          (23, "Quadrilaterals", "Triangles, quadrilaterals, circles"),
                          (35, "Circles", "Triangles, quadrilaterals, circles"),
                          (50, "Heron's Formula", "Perimeter and area"),
                          (56, "Surface Areas and Volumes", "Surface area and volume"), (71, "Statistics", "Data"),
                          (87, "Mathematical Modelling", "Proofs and modelling"), (104, "Answers", SKIP)],
    ("kannada", 10, 1): [(11, "Real Numbers", "Powers, roots, real numbers"),
                          (22, "Polynomials", "Expressions and equations"),
                          (37, "Pairs of Linear Equations", "Expressions and equations"),
                          (53, "Quadratic Equations", "Expressions and equations"),
                          (66, "Arithmetic Progressions", "Numbers and patterns"),
                          (91, "Triangles", "Triangles, quadrilaterals, circles"),
                          (118, "Coordinate Geometry", "Coordinate geometry"),
                          (133, "Proofs in Mathematics", "Proofs and modelling"), (158, "Answers", SKIP)],
    ("kannada", 10, 2): [(3, "Introduction to Trigonometry", "Trigonometry"),
                          (24, "Applications of Trigonometry", "Trigonometry"),
                          (35, "Circles", "Triangles, quadrilaterals, circles"),
                          (46, "Areas Related to Circles", "Perimeter and area"),
                          (53, "Surface Areas and Volumes", "Surface area and volume"), (65, "Statistics", "Data"),
                          (97, "Probability", "Probability"), (116, "Mathematical Modelling", "Proofs and modelling"),
                          (129, "Answers", SKIP)],
}

# The English editions have the same chapters in the same order, so they take their names and topics from the Kannada list.
# Only the first pages differ. Classes 6 to 8 are NCERT's "Ganita Prakash", one PDF per chapter joined into parts.
ENGLISH_STARTS = {
    (6, 1): [1, 18, 71, 103, 147], (6, 2): [1, 30, 80, 118, 158],
    (7, 1): [1, 39, 79, 134, 175, 209, 241, 275], (7, 2): [1, 24, 47, 67, 97, 136, 164],
    (8, 1): [1, 23, 61, 107, 146, 183, 218], (8, 2): [1, 33, 55, 70, 103, 135, 148],
    (9, 1): [11, 35, 53, 65, 70, 79, 93, 113], (9, 2): [5, 26, 38, 53, 59, 73, 89, 107],
    (10, 1): [13, 22, 36, 50, 60, 84, 110, 124, 145], (10, 2): [5, 25, 36, 46, 53, 63, 94, 110, 121],
}
CHAPTERS |= {("english", *k): [(page, *c[1:]) for page, c in zip(pages, CHAPTERS[("kannada", *k)])]
             for k, pages in ENGLISH_STARTS.items()}
# NCERT numbers the chapters of Class 8 Part 2 from 1; the Kannada edition goes on from Part 1.
CHAPTER_OFFSET = {("english", 8, 2): 7}


def chapter(medium: str, cls: int, part: int, page: int) -> tuple[str, str] | None:
    """(chapter, topic) for a PDF page, or None for pages that hold no problems: front matter, answers, cut-outs."""
    chapters = CHAPTERS.get((medium, cls, part))
    if chapters is None:
        return UNSORTED, UNSORTED
    found = [c for c in chapters if c[0] <= page]
    return found[-1][1:] if found and found[-1][2] != SKIP else None
