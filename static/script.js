let students = [];

function addStudent() {

    // Get input values
    let name = document.getElementById("name").value;
    let email = document.getElementById("email").value;
    let course = document.getElementById("course").value;

    // Check empty fields
    if (name === "" || email === "" || course === "") {
        alert("Please fill all fields!");
        return;
    }

    // Add student to array
    students.push({
        name: name,
        email: email,
        course: course
    });

    // Display students
    displayStudents();

    // Clear input fields
    document.getElementById("name").value = "";
    document.getElementById("email").value = "";
    document.getElementById("course").value = "";
}

function displayStudents() {

    let table = document.getElementById("studentList");

    table.innerHTML = "";

    students.forEach((student, index) => {

        let row = table.insertRow();

        row.insertCell(0).innerText = index + 1;
        row.insertCell(1).innerText = student.name;
        row.insertCell(2).innerText = student.email;
        row.insertCell(3).innerText = student.course;

    });
}

