import random
import uuid

from backend.app.agents.curriculum_planner import PRIORITY_TO_DIFFICULTY
from backend.app.core.config import DEFAULT_COURSE_ID, get_course


def _q(question, options, correct_answer, explanation):
    return {
        "question": question,
        "options": options,
        "correct_answer": correct_answer,
        "explanation": explanation,
    }


# ---------------------------------------------------------------------------
# Question bank: course -> topic -> level -> questions.
#
# "diagnostic" questions are reserved for the new-learner placement check so
# they never reappear in assignments; "easy", "medium" and "hard" are used by
# the assignment generator according to the topic's priority.
# ---------------------------------------------------------------------------

QUESTION_BANK = {
    "python": {
        "Variables": {
            "diagnostic": [
                _q("Which data type stores whole numbers?", ["str", "int", "list", "bool"], "int",
                   "int is the built-in type for whole numbers such as 10 or -3."),
            ],
            "easy": [
                _q("Which Python function checks the data type of a variable?", ["type()", "print()", "input()", "len()"], "type()",
                   "type() returns the data type of an object."),
                _q("Which value is a bool?", ["\"True\"", "1.0", "True", "[True]"], "True",
                   "True and False are the two bool values; \"True\" in quotes is a str."),
            ],
            "medium": [
                _q("What is the output of x = 10; x += 5; print(x)?", ["10", "15", "5", "Error"], "15",
                   "The += operator adds 5 to the existing value."),
                _q("What does int(\"7\") + 3 evaluate to?", ["\"73\"", "10", "Error", "7.3"], "10",
                   "int(\"7\") converts the string to the integer 7, then 7 + 3 = 10."),
            ],
            "hard": [
                _q("What is the output of x = [1, 2]; y = x; y.append(3); print(x)?", ["[1, 2]", "[1, 2, 3]", "[3]", "Error"], "[1, 2, 3]",
                   "Both variables reference the same list object."),
                _q("Which of these types is immutable?", ["list", "dict", "set", "tuple"], "tuple",
                   "A tuple cannot be changed after it is created; lists, dicts and sets can."),
            ],
        },
        "Loops": {
            "diagnostic": [
                _q("Which loop continues while a condition is true?", ["for", "while", "if", "try"], "while",
                   "A while loop repeats as long as its condition evaluates to True."),
            ],
            "easy": [
                _q("Which keyword is used to iterate over a sequence?", ["for", "if", "def", "class"], "for",
                   "A for loop iterates over sequence elements."),
                _q("Which statement exits a loop immediately?", ["continue", "pass", "break", "return"], "break",
                   "break terminates the nearest enclosing loop."),
            ],
            "medium": [
                _q("How many times does the body of for i in range(3) execute?", ["2", "3", "4", "1"], "3",
                   "range(3) generates 0, 1 and 2."),
                _q("What does continue do inside a loop?", ["Ends the loop", "Skips to the next iteration", "Restarts the program", "Pauses the loop"],
                   "Skips to the next iteration", "continue skips the rest of the current iteration."),
            ],
            "hard": [
                _q("What is printed by: total = 0; for i in range(1, 4): total += i; print(total)?", ["3", "6", "10", "4"], "6",
                   "range(1, 4) yields 1, 2 and 3, which sum to 6."),
                _q("What does list(range(10, 0, -3)) produce?", ["[10, 7, 4, 1]", "[10, 7, 4]", "[9, 6, 3]", "[]"], "[10, 7, 4, 1]",
                   "Starting at 10 and stepping by -3 until before 0 gives 10, 7, 4, 1."),
            ],
        },
        "Functions": {
            "diagnostic": [
                _q("What does a function return if it has no return statement?", ["0", "None", "False", "An error"], "None",
                   "Python functions return None when no return statement runs."),
            ],
            "easy": [
                _q("Which keyword defines a function in Python?", ["def", "function", "fun", "define"], "def",
                   "Python uses def to define functions."),
                _q("What are the values passed to a function during a call called?", ["Parameters", "Arguments", "Attributes", "Modules"], "Arguments",
                   "Arguments are the actual values; parameters are the names in the definition."),
            ],
            "medium": [
                _q("What does a return statement do?", ["Repeats a function", "Returns a value", "Prints automatically", "Stops Python"], "Returns a value",
                   "return sends a result back to the caller."),
                _q("Given def add(a, b=2): return a + b, what is add(3)?", ["3", "5", "Error", "None"], "5",
                   "b uses its default value 2, so 3 + 2 = 5."),
            ],
            "hard": [
                _q("What is the output of def f(x=[]): x.append(1); return x; print(f()); print(f())?", ["[1] then [1]", "[1] then [1, 1]", "Error", "[] then [1]"],
                   "[1] then [1, 1]", "A mutable default argument is shared across calls."),
                _q("What does *args collect in a function definition?", ["Keyword arguments as a dict", "Extra positional arguments as a tuple", "Only the first argument", "Global variables"],
                   "Extra positional arguments as a tuple", "*args gathers any extra positional arguments into a tuple."),
            ],
        },
        "Lists": {
            "diagnostic": [
                _q("What is the index of the first element in a Python list?", ["1", "0", "-1", "Any"], "0",
                   "Python indexing starts at zero."),
            ],
            "easy": [
                _q("Which method adds an item to the end of a list?", ["append()", "remove()", "pop()", "clear()"], "append()",
                   "append() adds an element to the end."),
                _q("Which function returns the number of items in a list?", ["size()", "count()", "len()", "length()"], "len()",
                   "len() returns how many items a sequence holds."),
            ],
            "medium": [
                _q("What is the output of [1, 2, 3][1]?", ["1", "2", "3", "Error"], "2",
                   "Python list indexing starts at zero."),
                _q("What does [10, 20, 30, 40][1:3] return?", ["[10, 20]", "[20, 30]", "[20, 30, 40]", "[30, 40]"], "[20, 30]",
                   "A slice includes the start index and excludes the stop index."),
            ],
            "hard": [
                _q("What is the output of [x*x for x in range(4) if x % 2 == 0]?", ["[0, 1, 4, 9]", "[0, 4]", "[1, 9]", "[2, 4]"], "[0, 4]",
                   "The comprehension squares only even numbers."),
                _q("What does nums = [3, 1, 2]; nums.sort(); print(nums) output?", ["None", "[3, 1, 2]", "[1, 2, 3]", "[3, 2, 1]"], "[1, 2, 3]",
                   "sort() reorders the list in place in ascending order."),
            ],
        },
        "OOP": {
            "diagnostic": [
                _q("In object-oriented programming, what is an object?", ["A function", "An instance of a class", "A module", "A loop"], "An instance of a class",
                   "A class is the blueprint; an object is a concrete instance of it."),
            ],
            "easy": [
                _q("Which keyword creates a class in Python?", ["class", "def", "object", "new"], "class",
                   "The class keyword defines a class."),
                _q("Inside a method, what does self refer to?", ["The class name", "The current instance", "The parent class", "The module"], "The current instance",
                   "self is the instance the method was called on."),
            ],
            "medium": [
                _q("What is the purpose of __init__?", ["Destroy an object", "Initialize an object", "Import a module", "Create a loop"], "Initialize an object",
                   "__init__ initializes a newly created instance."),
                _q("Bundling data with the methods that act on it is called...", ["Inheritance", "Encapsulation", "Polymorphism", "Iteration"], "Encapsulation",
                   "Encapsulation keeps related data and behaviour together."),
            ],
            "hard": [
                _q("Which OOP concept allows a child class to reuse parent class methods?", ["Encapsulation", "Inheritance", "Polymorphism", "Abstraction"], "Inheritance",
                   "Inheritance allows a class to derive behavior from another class."),
                _q("Different classes implementing the same method name in their own way is...", ["Abstraction", "Polymorphism", "Composition", "Encapsulation"], "Polymorphism",
                   "Polymorphism lets one interface have many implementations."),
            ],
        },
    },

    "sql": {
        "Queries": {
            "diagnostic": [
                _q("Which SQL statement retrieves data from a table?", ["GET", "SELECT", "FETCH", "READ"], "SELECT",
                   "SELECT is the statement used to query rows."),
            ],
            "easy": [
                _q("What does SELECT * return?", ["Only the first column", "All columns", "Only the primary key", "The row count"], "All columns",
                   "The * wildcard selects every column."),
                _q("Which clause names the table to read from?", ["WHERE", "FROM", "INTO", "TABLE"], "FROM",
                   "FROM specifies the source table."),
            ],
            "medium": [
                _q("Which keyword removes duplicate rows from a result?", ["UNIQUE", "DISTINCT", "SINGLE", "DIFFERENT"], "DISTINCT",
                   "SELECT DISTINCT returns each distinct row once."),
                _q("Which clause renames a column in the output?", ["RENAME", "AS", "LABEL", "SET"], "AS",
                   "AS assigns an alias, e.g. SELECT name AS student_name."),
            ],
            "hard": [
                _q("Which clause limits a query to the first 5 rows in PostgreSQL and SQLite?", ["TOP 5", "LIMIT 5", "FIRST 5", "ROWS 5"], "LIMIT 5",
                   "LIMIT restricts the number of rows returned."),
                _q("In what order is a query logically processed?", ["SELECT, FROM, WHERE", "FROM, WHERE, SELECT", "WHERE, SELECT, FROM", "SELECT, WHERE, FROM"], "FROM, WHERE, SELECT",
                   "Rows are read (FROM), filtered (WHERE), then projected (SELECT)."),
            ],
        },
        "Filtering": {
            "diagnostic": [
                _q("Which clause filters rows by a condition?", ["ORDER BY", "WHERE", "GROUP BY", "FROM"], "WHERE",
                   "WHERE keeps only rows that satisfy the condition."),
            ],
            "easy": [
                _q("Which clause sorts the result?", ["SORT BY", "ORDER BY", "GROUP BY", "ARRANGE"], "ORDER BY",
                   "ORDER BY sorts rows, ascending by default."),
                _q("Which keyword sorts in descending order?", ["DOWN", "DESC", "REVERSE", "LOW"], "DESC",
                   "ORDER BY column DESC sorts from highest to lowest."),
            ],
            "medium": [
                _q("Which condition matches names starting with 'A'?", ["name = 'A*'", "name LIKE 'A%'", "name IN 'A'", "name START 'A'"], "name LIKE 'A%'",
                   "% is the wildcard for any sequence of characters in LIKE."),
                _q("How do you test for a missing value?", ["= NULL", "IS NULL", "== NULL", "EQUALS NULL"], "IS NULL",
                   "NULL is not equal to anything, so use IS NULL."),
            ],
            "hard": [
                _q("WHERE age BETWEEN 18 AND 21 includes which ages?", ["19 and 20 only", "18 to 21 inclusive", "18 to 20", "19 to 21"], "18 to 21 inclusive",
                   "BETWEEN is inclusive on both ends."),
                _q("Which is equivalent to WHERE dept = 'HR' OR dept = 'IT'?", ["WHERE dept IN ('HR', 'IT')", "WHERE dept = ('HR', 'IT')", "WHERE dept LIKE 'HR,IT'", "WHERE dept BETWEEN 'HR' AND 'IT'"],
                   "WHERE dept IN ('HR', 'IT')", "IN tests membership in a list of values."),
            ],
        },
        "Joins": {
            "diagnostic": [
                _q("What does a JOIN do?", ["Deletes rows", "Combines rows from two tables", "Creates a table", "Sorts a table"], "Combines rows from two tables",
                   "A join combines related rows from two tables using a condition."),
            ],
            "easy": [
                _q("Which join returns only rows with a match in both tables?", ["LEFT JOIN", "INNER JOIN", "FULL JOIN", "CROSS JOIN"], "INNER JOIN",
                   "INNER JOIN keeps only matching pairs."),
                _q("Which keyword states the join condition?", ["WHERE", "ON", "WITH", "USING ONLY"], "ON",
                   "JOIN ... ON a.id = b.a_id defines how rows match."),
            ],
            "medium": [
                _q("A LEFT JOIN keeps which rows?", ["Only matches", "All rows from the left table", "All rows from the right table", "No rows"], "All rows from the left table",
                   "Unmatched left rows are kept with NULLs for the right-side columns."),
                _q("Unmatched columns in an outer join are filled with...", ["0", "Empty strings", "NULL", "The previous value"], "NULL",
                   "Outer joins use NULL where no matching row exists."),
            ],
            "hard": [
                _q("A CROSS JOIN of a 3-row table and a 4-row table returns how many rows?", ["7", "12", "4", "3"], "12",
                   "A cross join pairs every row with every row: 3 x 4 = 12."),
                _q("Joining a table to itself, e.g. employees to their managers, is called a...", ["Self join", "Natural join", "Inner loop", "Union"], "Self join",
                   "A self join uses two aliases of the same table."),
            ],
        },
        "Aggregation": {
            "diagnostic": [
                _q("Which function counts rows?", ["SUM()", "COUNT()", "TOTAL()", "NUM()"], "COUNT()",
                   "COUNT() returns the number of rows."),
            ],
            "easy": [
                _q("Which function returns the average of a column?", ["MEAN()", "AVG()", "MID()", "MEDIAN()"], "AVG()",
                   "AVG() computes the arithmetic mean."),
                _q("Which function returns the largest value?", ["TOP()", "MAX()", "HIGH()", "BIG()"], "MAX()",
                   "MAX() returns the highest value in a column."),
            ],
            "medium": [
                _q("Which clause groups rows to aggregate per category?", ["ORDER BY", "GROUP BY", "PARTITION", "CLUSTER"], "GROUP BY",
                   "GROUP BY produces one result row per group."),
                _q("Which clause filters groups after aggregation?", ["WHERE", "HAVING", "FILTER", "LIMIT"], "HAVING",
                   "HAVING filters on aggregated values; WHERE filters rows before grouping."),
            ],
            "hard": [
                _q("What does COUNT(column) ignore?", ["Duplicates", "NULL values", "Zero values", "Nothing"], "NULL values",
                   "COUNT(column) counts non-NULL values; COUNT(*) counts all rows."),
                _q("Why is WHERE COUNT(*) > 5 invalid?", ["COUNT needs a column", "Aggregates are not allowed in WHERE", "5 must be quoted", "It is valid"],
                   "Aggregates are not allowed in WHERE", "Aggregate conditions belong in HAVING."),
            ],
        },
        "Database Design": {
            "diagnostic": [
                _q("What uniquely identifies each row in a table?", ["Foreign key", "Primary key", "Index name", "Column alias"], "Primary key",
                   "A primary key is unique and not NULL for every row."),
            ],
            "easy": [
                _q("A column that references another table's primary key is a...", ["Primary key", "Foreign key", "Composite index", "View"], "Foreign key",
                   "Foreign keys link related tables."),
                _q("Which statement creates a new table?", ["MAKE TABLE", "CREATE TABLE", "NEW TABLE", "ADD TABLE"], "CREATE TABLE",
                   "CREATE TABLE defines a table and its columns."),
            ],
            "medium": [
                _q("What is the main goal of normalization?", ["Faster typing", "Reducing redundancy", "Adding more tables always", "Encrypting data"], "Reducing redundancy",
                   "Normalization removes duplicated data and update anomalies."),
                _q("Students and courses where each student takes many courses is which relationship?", ["One-to-one", "One-to-many", "Many-to-many", "None"], "Many-to-many",
                   "Many-to-many relationships are modelled with a junction table."),
            ],
            "hard": [
                _q("First normal form (1NF) requires that...", ["Every column is atomic", "There are no foreign keys", "Every table has 3 columns", "All columns are indexed"], "Every column is atomic",
                   "1NF forbids repeating groups and multi-valued cells."),
                _q("What do ACID transactions guarantee with 'Atomicity'?", ["Data is encrypted", "All steps succeed or none do", "Queries run in parallel", "Rows are sorted"],
                   "All steps succeed or none do", "Atomicity means a transaction is applied completely or not at all."),
            ],
        },
    },

    "web": {
        "HTML": {
            "diagnostic": [
                _q("What does HTML stand for?", ["HyperText Markup Language", "High Transfer Machine Language", "Hyperlink Text Management Logic", "Home Tool Markup Language"],
                   "HyperText Markup Language", "HTML is the markup language that structures web pages."),
            ],
            "easy": [
                _q("Which tag creates a hyperlink?", ["<link>", "<a>", "<href>", "<url>"], "<a>",
                   "The anchor tag <a href=\"...\"> creates a link."),
                _q("Which tag defines the largest heading?", ["<h6>", "<head>", "<h1>", "<title>"], "<h1>",
                   "<h1> is the top-level heading."),
            ],
            "medium": [
                _q("Which attribute provides alternative text for an image?", ["title", "alt", "src", "desc"], "alt",
                   "alt text is read by screen readers and shown if the image fails to load."),
                _q("Which element is semantic for site navigation links?", ["<div>", "<nav>", "<span>", "<menu-bar>"], "<nav>",
                   "<nav> marks a block of navigation links."),
            ],
            "hard": [
                _q("Which input type gives built-in email validation?", ["type=\"text\"", "type=\"email\"", "type=\"mail\"", "type=\"string\""], "type=\"email\"",
                   "Browsers validate the format of type=\"email\" fields."),
                _q("Which element associates a text label with a form input for accessibility?", ["<caption>", "<label>", "<legend>", "<span>"], "<label>",
                   "<label for=\"id\"> ties a visible label to its input."),
            ],
        },
        "CSS": {
            "diagnostic": [
                _q("What is CSS mainly used for?", ["Database queries", "Styling and layout", "Server logic", "Version control"], "Styling and layout",
                   "CSS controls how HTML elements look and are arranged."),
            ],
            "easy": [
                _q("Which property changes text color?", ["font-color", "color", "text-style", "foreground"], "color",
                   "color sets the text colour of an element."),
                _q("Which selector targets an element with id=\"main\"?", [".main", "#main", "main", "*main"], "#main",
                   "# selects by id; . selects by class."),
            ],
            "medium": [
                _q("In the box model, which property adds space inside the border?", ["margin", "padding", "outline", "gap"], "padding",
                   "Padding sits between the content and the border; margin is outside it."),
                _q("Which display value makes children lay out in a flexible row by default?", ["block", "inline", "flex", "table"], "flex",
                   "display: flex creates a flex container with a row main axis."),
            ],
            "hard": [
                _q("Which selector has the highest specificity?", ["p", ".note", "#intro", "div p"], "#intro",
                   "An id selector outranks class and element selectors."),
                _q("What does a media query like @media (max-width: 600px) enable?", ["Animations", "Responsive styles", "Database access", "Font loading"], "Responsive styles",
                   "Media queries apply styles based on viewport characteristics."),
            ],
        },
        "JavaScript": {
            "diagnostic": [
                _q("Which keyword declares a variable that cannot be reassigned?", ["var", "let", "const", "fixed"], "const",
                   "const creates a binding that cannot be reassigned."),
            ],
            "easy": [
                _q("How do you write a single-line comment in JavaScript?", ["# comment", "// comment", "<!-- comment -->", "REM comment"], "// comment",
                   "// starts a single-line comment."),
                _q("Which method prints a message to the browser console?", ["print()", "console.log()", "echo()", "write.console()"], "console.log()",
                   "console.log() writes to the developer console."),
            ],
            "medium": [
                _q("What does 2 === \"2\" evaluate to?", ["true", "false", "undefined", "Error"], "false",
                   "=== compares value and type without coercion."),
                _q("What is the value of [1, 2, 3].length?", ["2", "3", "4", "undefined"], "3",
                   "length returns the number of elements."),
            ],
            "hard": [
                _q("What does [1, 2, 3].map(x => x * 2) return?", ["[1, 2, 3]", "[2, 4, 6]", "6", "undefined"], "[2, 4, 6]",
                   "map returns a new array with the callback applied to each element."),
                _q("What does an async function always return?", ["A string", "A Promise", "undefined", "An array"], "A Promise",
                   "async functions wrap their result in a Promise."),
            ],
        },
        "DOM": {
            "diagnostic": [
                _q("What is the DOM?", ["A CSS framework", "A tree representation of the page", "A database", "A web server"], "A tree representation of the page",
                   "The Document Object Model represents the page as a tree of nodes."),
            ],
            "easy": [
                _q("Which method selects an element by its id?", ["document.getElementById()", "document.findId()", "document.id()", "window.getId()"], "document.getElementById()",
                   "getElementById returns the element with that id."),
                _q("Which property changes the text inside an element safely?", ["innerHTML", "textContent", "value", "style"], "textContent",
                   "textContent sets plain text and does not parse HTML."),
            ],
            "medium": [
                _q("Which method attaches a click handler?", ["onClick()", "addEventListener('click', fn)", "listen('click')", "attach('click')"], "addEventListener('click', fn)",
                   "addEventListener registers a handler for an event type."),
                _q("document.querySelector('.card') returns...", ["All .card elements", "The first .card element", "A CSS rule", "The card's text"], "The first .card element",
                   "querySelector returns the first match; querySelectorAll returns all."),
            ],
            "hard": [
                _q("What does event.preventDefault() do on a form submit?", ["Stops the page reload/default action", "Deletes the form", "Stops all JavaScript", "Clears the inputs"],
                   "Stops the page reload/default action", "It cancels the browser's default behaviour for the event."),
                _q("Handling clicks for many child elements with one listener on their parent is called...", ["Event bubbling", "Event delegation", "Event hoisting", "Event looping"],
                   "Event delegation", "Delegation relies on events bubbling up to a common ancestor."),
            ],
        },
        "HTTP": {
            "diagnostic": [
                _q("Which HTTP method is normally used to load a web page?", ["POST", "GET", "DELETE", "PATCH"], "GET",
                   "Browsers use GET to request pages and resources."),
            ],
            "easy": [
                _q("What does status code 404 mean?", ["Server error", "Not found", "Success", "Redirect"], "Not found",
                   "404 means the requested resource does not exist."),
                _q("What does the 'S' in HTTPS provide?", ["Speed", "Security (encryption)", "Storage", "Sessions"], "Security (encryption)",
                   "HTTPS encrypts traffic with TLS."),
            ],
            "medium": [
                _q("Which method is typically used to create a resource in a REST API?", ["GET", "POST", "HEAD", "OPTIONS"], "POST",
                   "POST submits data to create a new resource."),
                _q("Which status code range indicates success?", ["1xx", "2xx", "4xx", "5xx"], "2xx",
                   "2xx codes such as 200 and 201 indicate success."),
            ],
            "hard": [
                _q("Which header tells the server the request body is JSON?", ["Accept: json", "Content-Type: application/json", "Body: json", "Format: application/json"],
                   "Content-Type: application/json", "Content-Type describes the format of the body being sent."),
                _q("HTTP is described as stateless. What does that mean?", ["It cannot send data", "Each request is independent", "It has no headers", "It only works offline"],
                   "Each request is independent", "The server keeps no memory between requests unless cookies or tokens add it."),
            ],
        },
    },

    "dsa": {
        "Complexity": {
            "diagnostic": [
                _q("What does Big-O notation describe?", ["Exact run time in seconds", "How cost grows with input size", "Memory brand", "Code readability"], "How cost grows with input size",
                   "Big-O describes the growth rate of time or space as input grows."),
            ],
            "easy": [
                _q("Accessing an array element by index is...", ["O(1)", "O(n)", "O(log n)", "O(n^2)"], "O(1)",
                   "Index access is constant time."),
                _q("A single loop over n items is typically...", ["O(1)", "O(n)", "O(n^2)", "O(log n)"], "O(n)",
                   "Work grows linearly with the number of items."),
            ],
            "medium": [
                _q("Two nested loops each over n items are typically...", ["O(n)", "O(2n)", "O(n^2)", "O(log n)"], "O(n^2)",
                   "n iterations of an O(n) inner loop gives O(n^2)."),
                _q("Which grows slowest as n grows?", ["O(n)", "O(log n)", "O(n log n)", "O(n^2)"], "O(log n)",
                   "Logarithmic growth is slower than linear and above."),
            ],
            "hard": [
                _q("What is O(3n + 5) simplified?", ["O(3n)", "O(n)", "O(5)", "O(n + 5)"], "O(n)",
                   "Constants and lower-order terms are dropped."),
                _q("An algorithm that halves the problem each step runs in...", ["O(n)", "O(log n)", "O(n^2)", "O(1)"], "O(log n)",
                   "Repeated halving takes log2(n) steps."),
            ],
        },
        "Arrays": {
            "diagnostic": [
                _q("How are array elements stored in memory?", ["Randomly", "In contiguous locations", "As a tree", "In a hash table"], "In contiguous locations",
                   "Contiguous storage is what makes index access constant time."),
            ],
            "easy": [
                _q("What is the index of the last element in an array of length n?", ["n", "n - 1", "n + 1", "0"], "n - 1",
                   "Zero-based indexing puts the last element at n - 1."),
                _q("What is the cost of reading arr[i]?", ["O(1)", "O(n)", "O(i)", "O(log n)"], "O(1)",
                   "The address is computed directly from i."),
            ],
            "medium": [
                _q("Inserting at the front of an array of n elements costs...", ["O(1)", "O(n)", "O(log n)", "O(n^2)"], "O(n)",
                   "Every existing element must shift one position."),
                _q("Which technique uses two indices moving toward each other on a sorted array?", ["Recursion", "Two pointers", "Hashing", "Memoization"], "Two pointers",
                   "Two-pointer scans solve many sorted-array problems in O(n)."),
            ],
            "hard": [
                _q("A dynamic array doubles capacity when full. Appending is amortized...", ["O(n)", "O(1)", "O(log n)", "O(n^2)"], "O(1)",
                   "Occasional O(n) resizes average out to constant time per append."),
                _q("The maximum sum of a contiguous subarray can be found in O(n) using...", ["Binary search", "Kadane's algorithm", "Bubble sort", "DFS"], "Kadane's algorithm",
                   "Kadane's algorithm tracks the best sum ending at each index."),
            ],
        },
        "Stacks and Queues": {
            "diagnostic": [
                _q("A stack follows which order?", ["FIFO", "LIFO", "Random", "Sorted"], "LIFO",
                   "Last in, first out: the newest item is removed first."),
            ],
            "easy": [
                _q("A queue follows which order?", ["LIFO", "FIFO", "Priority only", "Random"], "FIFO",
                   "First in, first out: the oldest item is removed first."),
                _q("Which operation adds an item to the top of a stack?", ["enqueue", "push", "shift", "insert_at"], "push",
                   "push adds to the top; pop removes from the top."),
            ],
            "medium": [
                _q("Which structure is used for the browser 'Back' button?", ["Queue", "Stack", "Heap", "Graph"], "Stack",
                   "The most recently visited page is the first one returned to."),
                _q("Which structure suits a printer job line?", ["Stack", "Queue", "Tree", "Set"], "Queue",
                   "Jobs are processed in the order they arrive."),
            ],
            "hard": [
                _q("Checking whether brackets like ({[]}) are balanced is best done with a...", ["Queue", "Stack", "Linked list only", "Hash map only"], "Stack",
                   "Push opening brackets and pop to match each closing bracket."),
                _q("Breadth-first search of a graph uses a...", ["Stack", "Queue", "Heap", "Array sorted by value"], "Queue",
                   "BFS visits nodes level by level using a queue."),
            ],
        },
        "Linked Lists": {
            "diagnostic": [
                _q("What does each node of a singly linked list store?", ["Only data", "Data and a reference to the next node", "Data and an index", "Two arrays"],
                   "Data and a reference to the next node", "Nodes are chained through next references."),
            ],
            "easy": [
                _q("The first node of a linked list is called the...", ["Tail", "Head", "Root", "Base"], "Head",
                   "The head is the entry point to the list."),
                _q("The last node's next reference points to...", ["The head", "None / null", "Itself", "The middle"], "None / null",
                   "A null reference marks the end of the list."),
            ],
            "medium": [
                _q("Inserting a new node at the head costs...", ["O(1)", "O(n)", "O(log n)", "O(n^2)"], "O(1)",
                   "Only the head pointer and one next reference change."),
                _q("Accessing the k-th element of a linked list costs...", ["O(1)", "O(k)", "O(log k)", "O(k^2)"], "O(k)",
                   "You must follow k next references from the head."),
            ],
            "hard": [
                _q("Fast and slow pointers on a linked list are commonly used to...", ["Sort it", "Detect a cycle", "Encrypt it", "Index it"], "Detect a cycle",
                   "If a cycle exists the fast pointer eventually meets the slow one."),
                _q("A doubly linked list adds which reference to each node?", ["Parent", "Previous", "Random", "Child"], "Previous",
                   "Each node links to both its next and previous neighbours."),
            ],
        },
        "Sorting and Searching": {
            "diagnostic": [
                _q("Binary search requires the data to be...", ["Unsorted", "Sorted", "Unique", "Numeric only"], "Sorted",
                   "Binary search halves a sorted range each step."),
            ],
            "easy": [
                _q("Linear search on n items has worst-case time...", ["O(1)", "O(n)", "O(log n)", "O(n^2)"], "O(n)",
                   "It may inspect every element."),
                _q("Binary search on n sorted items runs in...", ["O(n)", "O(log n)", "O(1)", "O(n log n)"], "O(log n)",
                   "The search space halves on each comparison."),
            ],
            "medium": [
                _q("The worst-case time of bubble sort is...", ["O(n)", "O(n log n)", "O(n^2)", "O(log n)"], "O(n^2)",
                   "Bubble sort compares adjacent pairs in nested passes."),
                _q("Merge sort's time complexity is...", ["O(n^2)", "O(n log n)", "O(n)", "O(log n)"], "O(n log n)",
                   "It splits log n times and merges in linear time per level."),
            ],
            "hard": [
                _q("A sort that keeps equal elements in their original order is called...", ["Stable", "In-place", "Greedy", "Adaptive"], "Stable",
                   "Stability preserves the relative order of equal keys."),
                _q("Quicksort degrades to O(n^2) when...", ["The data is random", "Pivots are consistently the smallest or largest", "n is even", "It uses recursion"],
                   "Pivots are consistently the smallest or largest", "Unbalanced partitions remove the divide-and-conquer benefit."),
            ],
        },
    },

    "ml": {
        "Data Preparation": {
            "diagnostic": [
                _q("In a dataset, what is a 'feature'?", ["The prediction target", "An input variable", "A model type", "An error metric"], "An input variable",
                   "Features are the inputs a model learns from."),
            ],
            "easy": [
                _q("Why split data into training and test sets?", ["To save memory", "To measure performance on unseen data", "To train faster", "To remove labels"],
                   "To measure performance on unseen data", "The test set estimates how the model generalizes."),
                _q("Which is a common way to handle missing numeric values?", ["Delete the column always", "Impute with the mean or median", "Replace with text", "Ignore the model"],
                   "Impute with the mean or median", "Imputation fills gaps with a sensible estimate."),
            ],
            "medium": [
                _q("Converting a 'colour' column into separate 0/1 columns is called...", ["Normalization", "One-hot encoding", "Clustering", "Regularization"], "One-hot encoding",
                   "One-hot encoding turns categories into binary indicator columns."),
                _q("Scaling features to a similar range mainly helps...", ["Distance- and gradient-based models", "Decision trees only", "Data storage", "Label quality"],
                   "Distance- and gradient-based models", "Algorithms like k-NN and gradient descent are sensitive to feature scale."),
            ],
            "hard": [
                _q("Fitting a scaler on the full dataset before splitting causes...", ["Underfitting", "Data leakage", "Faster training", "Class imbalance"], "Data leakage",
                   "Test-set information leaks into training; fit preprocessing on training data only."),
                _q("Standardization transforms a feature to have...", ["Range 0 to 1", "Mean 0 and standard deviation 1", "Only positive values", "Integer values"],
                   "Mean 0 and standard deviation 1", "Standardization subtracts the mean and divides by the standard deviation."),
            ],
        },
        "Supervised Learning": {
            "diagnostic": [
                _q("Supervised learning trains on...", ["Unlabelled data", "Labelled examples", "Random noise", "Only images"], "Labelled examples",
                   "Each training example has a known target value."),
            ],
            "easy": [
                _q("Predicting a house price is which kind of task?", ["Classification", "Regression", "Clustering", "Dimensionality reduction"], "Regression",
                   "Regression predicts a continuous number."),
                _q("Predicting whether an email is spam is which kind of task?", ["Regression", "Classification", "Clustering", "Ranking only"], "Classification",
                   "Classification predicts a discrete category."),
            ],
            "medium": [
                _q("Linear regression fits a model by minimizing...", ["Accuracy", "Squared error between predictions and targets", "The number of features", "Training time"],
                   "Squared error between predictions and targets", "Ordinary least squares minimizes the sum of squared residuals."),
                _q("Logistic regression outputs...", ["A cluster id", "A probability between 0 and 1", "Any real number", "A sorted list"], "A probability between 0 and 1",
                   "The sigmoid maps a linear score to a probability."),
            ],
            "hard": [
                _q("In k-nearest neighbours, a very small k tends to...", ["Underfit", "Overfit", "Ignore the data", "Always be optimal"], "Overfit",
                   "With k = 1 the model follows individual noisy points."),
                _q("Gradient descent updates parameters in which direction?", ["Along the gradient", "Opposite to the gradient", "Randomly", "Toward zero always"], "Opposite to the gradient",
                   "Moving against the gradient decreases the loss."),
            ],
        },
        "Model Evaluation": {
            "diagnostic": [
                _q("Accuracy measures...", ["The share of correct predictions", "Training speed", "Model size", "Number of features"], "The share of correct predictions",
                   "Accuracy = correct predictions / total predictions."),
            ],
            "easy": [
                _q("Which table summarises true/false positives and negatives?", ["Pivot table", "Confusion matrix", "Hash table", "Lookup table"], "Confusion matrix",
                   "A confusion matrix counts each prediction outcome."),
                _q("Which metric is common for regression?", ["Accuracy", "Mean squared error", "F1 score", "Recall"], "Mean squared error",
                   "MSE averages the squared prediction errors."),
            ],
            "medium": [
                _q("Precision answers which question?", ["Of actual positives, how many were found?", "Of predicted positives, how many were correct?", "How fast is the model?", "How many features matter?"],
                   "Of predicted positives, how many were correct?", "Precision = TP / (TP + FP)."),
                _q("Recall answers which question?", ["Of actual positives, how many were found?", "Of predicted positives, how many were correct?", "How large is the test set?", "How many classes exist?"],
                   "Of actual positives, how many were found?", "Recall = TP / (TP + FN)."),
            ],
            "hard": [
                _q("Why can accuracy mislead on imbalanced data?", ["It is too slow", "Predicting the majority class scores high", "It needs labels", "It ignores the training set"],
                   "Predicting the majority class scores high", "With 99% negatives, always predicting negative gives 99% accuracy."),
                _q("k-fold cross-validation...", ["Trains once on all data", "Rotates which fold is held out for validation", "Removes outliers", "Selects features randomly"],
                   "Rotates which fold is held out for validation", "Each fold serves as validation once, giving a more stable estimate."),
            ],
        },
        "Overfitting": {
            "diagnostic": [
                _q("A model that is excellent on training data but poor on new data is...", ["Underfitting", "Overfitting", "Well-calibrated", "Converged"], "Overfitting",
                   "Overfitting means memorizing training noise instead of general patterns."),
            ],
            "easy": [
                _q("A model too simple to capture the pattern is...", ["Overfitting", "Underfitting", "Regularized", "Ensembled"], "Underfitting",
                   "Underfitting gives high error on both training and test data."),
                _q("Which usually reduces overfitting?", ["More relevant training data", "Fewer test samples", "More epochs always", "Removing validation"], "More relevant training data",
                   "More data makes noise harder to memorize."),
            ],
            "medium": [
                _q("Regularization works by...", ["Adding a penalty on model complexity", "Removing the loss function", "Duplicating data", "Increasing learning rate"],
                   "Adding a penalty on model complexity", "Penalties such as L1/L2 discourage large weights."),
                _q("Stopping training when validation loss starts rising is called...", ["Early stopping", "Dropout", "Bagging", "Pruning data"], "Early stopping",
                   "Early stopping halts before the model starts memorizing."),
            ],
            "hard": [
                _q("High variance in the bias-variance trade-off corresponds to...", ["Underfitting", "Overfitting", "Perfect fit", "Data leakage"], "Overfitting",
                   "High variance means predictions change a lot with the training sample."),
                _q("L1 regularization tends to...", ["Increase all weights", "Drive some weights exactly to zero", "Remove the bias term", "Add more features"],
                   "Drive some weights exactly to zero", "L1 produces sparse models, acting as feature selection."),
            ],
        },
        "Clustering": {
            "diagnostic": [
                _q("Clustering is an example of...", ["Supervised learning", "Unsupervised learning", "Reinforcement learning", "Data labelling"], "Unsupervised learning",
                   "Clustering groups unlabelled data by similarity."),
            ],
            "easy": [
                _q("In k-means, what does k represent?", ["Number of features", "Number of clusters", "Number of iterations", "Learning rate"], "Number of clusters",
                   "k is the number of groups the algorithm forms."),
                _q("What is a cluster centroid?", ["The first data point", "The mean position of a cluster", "An outlier", "A label"], "The mean position of a cluster",
                   "k-means represents each cluster by its centroid."),
            ],
            "medium": [
                _q("k-means assigns each point to...", ["A random cluster", "The nearest centroid", "The largest cluster", "Every cluster"], "The nearest centroid",
                   "Points join the cluster whose centroid is closest."),
                _q("The 'elbow method' helps choose...", ["The learning rate", "A good value of k", "The test split", "The distance unit"], "A good value of k",
                   "Plot error against k and look for where improvement levels off."),
            ],
            "hard": [
                _q("Why should features be scaled before k-means?", ["It is required by Python", "Distances are dominated by large-scale features", "It reduces k", "It labels the data"],
                   "Distances are dominated by large-scale features", "k-means relies on Euclidean distance."),
                _q("Which algorithm can find arbitrarily shaped clusters and mark noise points?", ["k-means", "DBSCAN", "Linear regression", "Naive Bayes"], "DBSCAN",
                   "DBSCAN groups dense regions and labels sparse points as noise."),
            ],
        },
    },
    "stats": {
        "Descriptive Statistics": {
            "diagnostic": [
                _q("Which measure of centre is least affected by outliers?", ["Mean", "Median", "Range", "Variance"], "Median",
                   "The median is the middle sorted value, so extreme values barely move it."),
            ],
            "easy": [
                _q("The mean of 2, 4 and 9 is...", ["4", "5", "6", "15"], "5",
                   "The mean is the sum (15) divided by the count (3)."),
                _q("The most frequent value in a dataset is the...", ["Mean", "Median", "Mode", "Range"], "Mode",
                   "The mode is the value that appears most often."),
            ],
            "medium": [
                _q("The standard deviation is...", ["The square of the variance", "The square root of the variance", "Q3 minus Q1", "The maximum minus the minimum"],
                   "The square root of the variance", "Taking the square root puts the spread back in the data's own unit."),
                _q("The interquartile range (IQR) is...", ["Q3 minus Q1", "Max minus min", "Mean minus median", "Q2 minus Q1"], "Q3 minus Q1",
                   "The IQR covers the middle 50% of the data."),
            ],
            "hard": [
                _q("In a right-skewed distribution the mean is usually...", ["Less than the median", "Greater than the median", "Equal to the mode", "Zero"],
                   "Greater than the median", "The long right tail pulls the mean upward."),
                _q("A correlation of -0.9 between two variables means...", ["No relationship", "A strong negative linear relationship", "One causes the other", "A weak positive relationship"],
                   "A strong negative linear relationship", "Values near -1 show a strong negative linear relationship; correlation does not imply causation."),
            ],
        },
        "Probability": {
            "diagnostic": [
                _q("If P(A) = 0.3, what is P(not A)?", ["0.3", "0.7", "1.3", "0"], "0.7",
                   "P(not A) = 1 - P(A)."),
            ],
            "easy": [
                _q("A probability of 1 means the event is...", ["Impossible", "Certain", "Unlikely", "Independent"], "Certain",
                   "Probabilities run from 0 (impossible) to 1 (certain)."),
                _q("The probability of heads on a fair coin is...", ["0.25", "0.5", "1", "2"], "0.5",
                   "Two equally likely outcomes give each a probability of 0.5."),
            ],
            "medium": [
                _q("For independent events A and B, P(A and B) equals...", ["P(A) + P(B)", "P(A) x P(B)", "P(A) - P(B)", "P(A | B) x P(A)"], "P(A) x P(B)",
                   "Independence means the probabilities multiply."),
                _q("P(A | B) is defined as...", ["P(A) x P(B)", "P(A and B) / P(B)", "P(B) / P(A)", "P(A) + P(B)"], "P(A and B) / P(B)",
                   "Conditional probability restricts attention to cases where B happened."),
            ],
            "hard": [
                _q("Bayes' theorem turns a prior P(A) into...", ["A p-value", "A posterior P(A | B)", "A variance", "An expected value"], "A posterior P(A | B)",
                   "Bayes' theorem updates a belief after seeing evidence B."),
                _q("The expected value of a fair six-sided die is...", ["3", "3.5", "4", "6"], "3.5",
                   "(1+2+3+4+5+6)/6 = 3.5."),
            ],
        },
        "Distributions": {
            "diagnostic": [
                _q("Which distribution is symmetric and bell-shaped?", ["Poisson", "Uniform", "Normal", "Bernoulli"], "Normal",
                   "The normal (Gaussian) distribution is the classic bell curve."),
            ],
            "easy": [
                _q("A normal distribution is described by its...", ["Mean and standard deviation", "Mode only", "Minimum and maximum", "Number of trials"],
                   "Mean and standard deviation", "The mean sets the centre and the standard deviation the spread."),
                _q("Which distribution models a single success/failure trial?", ["Normal", "Bernoulli", "Poisson", "Uniform"], "Bernoulli",
                   "A Bernoulli trial has exactly two outcomes."),
            ],
            "medium": [
                _q("In a normal distribution, about what share of values lies within one standard deviation of the mean?", ["50%", "68%", "95%", "99.7%"], "68%",
                   "The 68-95-99.7 rule: 68% within one, 95% within two, 99.7% within three."),
                _q("The mean of a binomial distribution with n trials and success probability p is...", ["n + p", "n x p", "p / n", "n - p"], "n x p",
                   "On average you expect n x p successes."),
            ],
            "hard": [
                _q("A z-score of 2 means the value is...", ["2% above the mean", "2 standard deviations above the mean", "Twice the mean", "In the 2nd percentile"],
                   "2 standard deviations above the mean", "z = (x - mean) / standard deviation."),
                _q("The central limit theorem says that as sample size grows, sample means...", ["Become uniform", "Approach a normal distribution", "Equal the median", "Stop varying entirely"],
                   "Approach a normal distribution", "This holds whatever the shape of the original distribution."),
            ],
        },
        "Hypothesis Testing": {
            "diagnostic": [
                _q("The null hypothesis usually states that...", ["There is an effect", "There is no effect or difference", "The sample is biased", "The p-value is zero"],
                   "There is no effect or difference", "H0 is the default 'nothing is happening' claim."),
            ],
            "easy": [
                _q("A common significance level is...", ["0.5", "0.05", "5", "0.95"], "0.05",
                   "Results with p < 0.05 are commonly treated as significant."),
                _q("Comparing two versions of a product with a test is called...", ["A/B testing", "Clustering", "Normalization", "Regression"], "A/B testing",
                   "A/B testing applies hypothesis testing to two versions."),
            ],
            "medium": [
                _q("If the p-value is below the significance level, you...", ["Accept H0 as proven", "Reject the null hypothesis", "Increase the sample", "Ignore the result"],
                   "Reject the null hypothesis", "A small p-value means the data are unlikely under H0."),
                _q("Which test compares the means of two groups?", ["Chi-square test", "Two-sample t-test", "PCA", "k-means"], "Two-sample t-test",
                   "A t-test compares means; chi-square tests independence of categorical variables."),
            ],
            "hard": [
                _q("Rejecting a true null hypothesis is a...", ["Type I error", "Type II error", "Power", "Confidence interval"], "Type I error",
                   "A Type I error is a false positive."),
                _q("Increasing the sample size usually...", ["Lowers statistical power", "Increases statistical power", "Changes the null hypothesis", "Raises the significance level"],
                   "Increases statistical power", "More data make it easier to detect a real effect."),
            ],
        },
        "Linear Algebra": {
            "diagnostic": [
                _q("In a dataset matrix, each column usually represents...", ["An example", "A feature", "A label only", "A model"], "A feature",
                   "Rows are examples and columns are features."),
            ],
            "easy": [
                _q("The dot product of [1, 2] and [3, 4] is...", ["7", "10", "11", "24"], "11",
                   "1x3 + 2x4 = 11."),
                _q("The transpose of a matrix...", ["Inverts it", "Swaps its rows and columns", "Doubles it", "Removes the diagonal"], "Swaps its rows and columns",
                   "Row i becomes column i."),
            ],
            "medium": [
                _q("Multiplying a 2 x 3 matrix by a 3 x 4 matrix gives a matrix of shape...", ["2 x 4", "3 x 3", "4 x 2", "Not possible"], "2 x 4",
                   "The inner dimensions (3) must match; the result takes the outer ones."),
                _q("Two vectors are orthogonal when their dot product is...", ["1", "0", "Negative", "Equal to their lengths"], "0",
                   "A zero dot product means the vectors are at right angles."),
            ],
            "hard": [
                _q("PCA reduces features using the eigenvectors of the...", ["Identity matrix", "Covariance matrix", "Label vector", "Confusion matrix"], "Covariance matrix",
                   "They point in the directions of greatest variance."),
                _q("Gradient descent moves weights...", ["In the direction of the gradient", "Opposite to the gradient of the loss", "Randomly", "Only when the loss is zero"],
                   "Opposite to the gradient of the loss", "Stepping against the gradient lowers the loss; the learning rate sets the step size."),
            ],
        },
    },
}

def get_question_bank(course_id):
    get_course(course_id)  # raises ValueError for unknown courses
    return QUESTION_BANK[course_id]


def build_diagnostic(course_id=DEFAULT_COURSE_ID):
    """Short placement check for new learners: one question per course topic."""
    course = get_course(course_id)
    bank = get_question_bank(course_id)

    questions = []

    for index, topic in enumerate(course["topics"], 1):
        question = bank[topic]["diagnostic"][0]
        questions.append({
            "question_id": f"{course_id}-diagnostic-{index}",
            "topic": topic,
            "difficulty": "easy",
            **question
        })

    return questions


def diagnostic_answer_key(course_id=DEFAULT_COURSE_ID):
    """question_id -> correct answer, so diagnostics are graded server-side."""
    return {
        question["question_id"]: question["correct_answer"]
        for question in build_diagnostic(course_id)
    }


def generate_assignment(learning_path, course_id=DEFAULT_COURSE_ID, exclude_questions=None):
    """Assignment generator agent: pick one question per topic at the recommended difficulty.

    exclude_questions is a set of question texts the learner has already seen;
    they are avoided when an alternative exists.
    """
    bank = get_question_bank(course_id)
    exclude_questions = set(exclude_questions or [])
    questions = []

    for item in learning_path:
        topic = item["topic"]
        difficulty = (
            item.get("recommended_difficulty")
            or PRIORITY_TO_DIFFICULTY.get(item.get("priority", "Medium"), "medium")
        )

        topic_questions = bank.get(topic, {})
        available_questions = topic_questions.get(difficulty, [])

        if not available_questions:
            available_questions = topic_questions.get("medium", [])
            difficulty = "medium"

        if not available_questions:
            continue

        unseen = [q for q in available_questions if q["question"] not in exclude_questions]
        selected = random.choice(unseen or available_questions)

        questions.append({
            "question_id": str(uuid.uuid4()),
            "topic": topic,
            "difficulty": difficulty,
            **selected
        })

    return {
        "course_id": course_id,
        "total_questions": len(questions),
        "questions": questions
    }
