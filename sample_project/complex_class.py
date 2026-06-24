class student_system:
    """
    This class intentionally contains a Complex Class / God Class smell.
    It handles:
    - Student data
    - Grade management
    - GPA calculation
    - Report generation
    - Notifications
    - Data export

    This violates Single Responsibility Principle.
    """

    def __init__(self, student_id, first_name, last_name, attendance_percentage):
        # Student data
        self.student_id = student_id
        self.first_name = first_name
        self.last_name = last_name
        self.attendance_percentage = attendance_percentage

        # Grade storage (moved inside same class → complexity increase)
        self.grades = {
            "math": 0,
            "science": 0,
            "english": 0,
            "history": 0,
            "art": 0,
            "music": 0
        }

    # ---------------- STUDENT ----------------
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"

    # ---------------- GRADE MANAGEMENT ----------------
    def update_grade(self, subject, grade):
        self.grades[subject] = grade

    def calculate_gpa(self):
        return sum(self.grades.values()) / len(self.grades)

    def is_passing(self):
        return self.calculate_gpa() >= 50 and self.attendance_percentage >= 75

    # ---------------- REPORT GENERATION ----------------
    def generate_report(self):
        gpa = self.calculate_gpa()

        status = "PASS" if self.is_passing() else "FAIL"

        return (
            f"Student: {self.get_full_name()} | "
            f"GPA: {gpa:.2f} | "
            f"Status: {status}"
        )

    # ---------------- NOTIFICATIONS ----------------
    def send_grade_notification(self):
        print(
            f"Sending email notification to student "
            f"{self.student_id}..."
        )
        return True

    # ---------------- EXPORT ----------------
    def export_student(self):
        return (
            f'{{"id": {self.student_id}, '
            f'"name": "{self.get_full_name()}"}}'
        )


# ---------------- MAIN ----------------

student = StudentSystem(1, "Ali", "Khan", 85)

student.update_grade("math", 80)
student.update_grade("science", 75)
student.update_grade("english", 90)
student.update_grade("history", 70)
student.update_grade("art", 88)
student.update_grade("music", 92)

print(student.generate_report())

student.send_grade_notification()

print(student.export_student())
