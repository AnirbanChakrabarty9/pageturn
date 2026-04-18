-- PageTurn: Sample seed data
-- Run after init_db.sql to populate the database with test data.

BEGIN;

-- Books
INSERT INTO books (title, author, isbn, publisher, total_copies, available_copies) VALUES
('Clean Code', 'Robert Martin', '9780132350884', 'Prentice Hall', 3, 3),
('The Pragmatic Programmer', 'David Thomas', '9780135957059', 'Addison-Wesley', 2, 2),
('Design Patterns', 'Erich Gamma', '9780201633610', 'Addison-Wesley', 2, 2),
('Refactoring', 'Martin Fowler', '9780134757599', 'Addison-Wesley', 3, 3),
('Introduction to Algorithms', 'Thomas Cormen', '9780262046305', 'MIT Press', 4, 4),
('The Mythical Man-Month', 'Frederick Brooks', '9780201835953', 'Addison-Wesley', 2, 2),
('Structure and Interpretation of Computer Programs', 'Harold Abelson', '9780262510875', 'MIT Press', 2, 2),
('Designing Data-Intensive Applications', 'Martin Kleppmann', '9781449373320', 'O''Reilly Media', 3, 3),
('System Design Interview', 'Alex Xu', '9798664653403', 'Byte Code LLC', 5, 5),
('Python Crash Course', 'Eric Matthes', '9781718502703', 'No Starch Press', 4, 4);

-- Members
INSERT INTO members (name, email, phone) VALUES
('Anirban Chakrabarty', 'anirban@example.com', '9876543210'),
('Priya Sharma', 'priya.sharma@example.com', '9812345678'),
('Rahul Deshmukh', 'rahul.d@example.com', '9845671234');

COMMIT;
