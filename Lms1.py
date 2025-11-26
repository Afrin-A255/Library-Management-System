#!/usr/bin/env python3
"""
Simple Library Management System
Features:
- Add books
- Display available books
- Borrow/issue books (saved to a text file)
- Return books
- Student dictionary management
- Uses classes, list, set, dict, file saving, and error handling
"""

import datetime
import os
from typing import List, Dict, Set

ISSUED_FILE = "issued_books.txt"

class BookNotAvailableError(Exception):
    pass

class Book:
    def __init__(self, book_id: str, title: str, author: str, copies: int = 1):
        self.book_id = str(book_id)
        self.title = title
        self.author = author
        self.total_copies = max(0, int(copies))
        # available copies will be managed by Library (via available_set and inventory list)

    def __repr__(self):
        return f"Book({self.book_id!r}, {self.title!r}, {self.author!r}, total={self.total_copies})"

class Student:
    def __init__(self, student_id: str, name: str):
        self.student_id = str(student_id)
        self.name = name
        # Set of book_ids currently issued to this student
        self.issued_books: Set[str] = set()

    def __repr__(self):
        return f"Student({self.student_id!r}, {self.name!r}, issued={list(self.issued_books)})"

class Library:
    def __init__(self):
        # inventory: list of Book objects
        self.inventory: List[Book] = []
        # map book_id -> number of available copies
        self.available: Dict[str, int] = {}
        # students: dict student_id -> Student
        self.students: Dict[str, Student] = {}
        # quick map book_id -> Book object
        self.book_map: Dict[str, Book] = {}

    # ---------- Book & Student management ----------
    def add_book(self, book_id: str, title: str, author: str, copies: int = 1):
        if book_id in self.book_map:
            # If book exists, increase copies
            book = self.book_map[book_id]
            book.total_copies += copies
            self.available[book_id] = self.available.get(book_id, 0) + copies
            print(f"Updated book '{book.title}' (ID: {book_id}) - total copies now {book.total_copies}")
        else:
            book = Book(book_id, title, author, copies)
            self.inventory.append(book)
            self.book_map[book_id] = book
            self.available[book_id] = copies
            print(f"Added book '{title}' (ID: {book_id}, copies: {copies})")

    def register_student(self, student_id: str, name: str):
        if student_id in self.students:
            print(f"Student ID {student_id} already registered as '{self.students[student_id].name}'.")
            return
        self.students[student_id] = Student(student_id, name)
        print(f"Registered student '{name}' with ID {student_id}")

    def display_available_books(self):
        print("\nAvailable books:")
        rows = []
        for book in self.inventory:
            avail = self.available.get(book.book_id, 0)
            if avail > 0:
                rows.append((book.book_id, book.title, book.author, avail))
        if not rows:
            print("  No books available right now.")
            return
        print(f"{'ID':<10}{'Title':<35}{'Author':<25}{'Available':>10}")
        print("-"*80)
        for r in rows:
            print(f"{r[0]:<10}{r[1]:<35}{r[2]:<25}{r[3]:>10}")

    # ---------- Issue & Return ----------
    def issue_book(self, student_id: str, book_id: str):
        # check student
        student = self.students.get(student_id)
        if student is None:
            raise ValueError(f"Student ID {student_id} is not registered.")

        # check book existence
        if book_id not in self.book_map:
            raise ValueError(f"Book ID {book_id} does not exist in library.")

        # check availability
        avail = self.available.get(book_id, 0)
        if avail <= 0:
            raise BookNotAvailableError(f"Book '{self.book_map[book_id].title}' is not available right now.")

        # issue
        self.available[book_id] = avail - 1
        student.issued_books.add(book_id)
        self._write_issue_record(student, self.book_map[book_id])
        print(f"Issued '{self.book_map[book_id].title}' to {student.name} (ID: {student_id}).")

    def return_book(self, student_id: str, book_id: str):
        student = self.students.get(student_id)
        if student is None:
            raise ValueError(f"Student ID {student_id} is not registered.")

        if book_id not in student.issued_books:
            raise ValueError(f"Student {student.name} (ID: {student_id}) does not have book ID {book_id} issued.")

        # return
        student.issued_books.remove(book_id)
        self.available[book_id] = self.available.get(book_id, 0) + 1
        self._write_return_record(student, self.book_map[book_id])
        print(f"Book '{self.book_map[book_id].title}' returned by {student.name} (ID: {student_id}).")

    # ---------- File saving (issued books) ----------
    def _write_issue_record(self, student: Student, book: Book):
        timestamp = datetime.datetime.now().isoformat(sep=' ', timespec='seconds')
        line = f"ISSUE | {timestamp} | {student.student_id} | {student.name} | {book.book_id} | {book.title}\n"
        with open(ISSUED_FILE, "a", encoding="utf-8") as f:
            f.write(line)

    def _write_return_record(self, student: Student, book: Book):
        timestamp = datetime.datetime.now().isoformat(sep=' ', timespec='seconds')
        line = f"RETURN| {timestamp} | {student.student_id} | {student.name} | {book.book_id} | {book.title}\n"
        with open(ISSUED_FILE, "a", encoding="utf-8") as f:
            f.write(line)

    def show_issued_log(self, tail: int = 50):
        print(f"\nLast {tail} lines from {ISSUED_FILE}:")
        if not os.path.exists(ISSUED_FILE):
            print("  No issued record file found.")
            return
        with open(ISSUED_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()
        for line in lines[-tail:]:
            print(line.strip())

    # ---------- Utility ----------
    def student_info(self, student_id: str):
        student = self.students.get(student_id)
        if not student:
            print(f"Student ID {student_id} not found.")
            return
        print(f"\nStudent: {student.name} (ID: {student.student_id})")
        if not student.issued_books:
            print("  No books currently issued.")
            return
        print("  Issued books:")
        for bid in student.issued_books:
            book = self.book_map.get(bid)
            if book:
                print(f"   - {bid}: {book.title} by {book.author}")
            else:
                print(f"   - {bid}: <book record not found>")

# ----------------------- Command Line Interface -----------------------

def main():
    lib = Library()

    # Pre-populate with some books (optional)
    lib.add_book("B001", "Introduction to Python", "A. Author", copies=3)
    lib.add_book("B002", "Data Structures", "B. Author", copies=2)
    lib.add_book("B010", "Algorithms Unlocked", "C. Author", copies=1)

    # Pre-register a student (optional)
    lib.register_student("S1001", "Alice")
    lib.register_student("S1002", "Bob")

    def cmd_add_book():
        bid = input("Enter book ID: ").strip()
        title = input("Title: ").strip()
        author = input("Author: ").strip()
        try:
            copies = int(input("Copies: ").strip() or "1")
        except ValueError:
            print("Invalid number for copies. Using 1.")
            copies = 1
        lib.add_book(bid, title, author, copies)

    def cmd_register_student():
        sid = input("Student ID: ").strip()
        name = input("Student name: ").strip()
        lib.register_student(sid, name)

    def cmd_display_books():
        lib.display_available_books()

    def cmd_issue_book():
        sid = input("Student ID: ").strip()
        bid = input("Book ID: ").strip()
        try:
            lib.issue_book(sid, bid)
        except Exception as e:
            print("Error:", e)

    def cmd_return_book():
        sid = input("Student ID: ").strip()
        bid = input("Book ID: ").strip()
        try:
            lib.return_book(sid, bid)
        except Exception as e:
            print("Error:", e)

    def cmd_show_issued():
        lib.show_issued_log()

    def cmd_student_info():
        sid = input("Student ID: ").strip()
        lib.student_info(sid)

    def cmd_quit():
        print("Goodbye.")
        raise SystemExit()

    # Work mapping (command number -> function)
    commands = {
        "1": ("Add book", cmd_add_book),
        "2": ("Register student", cmd_register_student),
        "3": ("Display available books", cmd_display_books),
        "4": ("Issue/borrow book", cmd_issue_book),
        "5": ("Return book", cmd_return_book),
        "6": ("Show issued log file", cmd_show_issued),
        "7": ("Student info", cmd_student_info),
        "0": ("Quit", cmd_quit),
    }

    while True:
        print("\nLibrary Menu:")
        for key in sorted(commands.keys(), key=lambda k: (k != "0", k)):
            print(f" {key}. {commands[key][0]}")
        choice = input("Choose option: ").strip()
        action = commands.get(choice)
        if not action:
            print("Invalid choice. Try again.")
            continue
        # execute mapped function
        try:
            action[1]()  # call function
        except SystemExit:
            break
        except Exception as e:
            print("Unhandled error:", e)

if __name__ == "__main__":
    main()
