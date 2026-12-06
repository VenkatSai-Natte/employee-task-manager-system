def get_employee_id():
    while True:
        try:
            employee_id = int(input("Enter employee ID: "))
        except ValueError:
            print("Invalid employee ID. Please enter a number.")
            continue

        if employee_id > 0:
            return employee_id
        else:
            print("ID must be greater than 0.")


def get_employee_name():
    while True:
        name = input("Enter employee name: ").strip()
        if name == "":
            print("Name cannot be empty.")
        else:
            return name


def get_employee_email():
    while True:
        email = input("Enter employee email: ").strip().lower()
        if email == "":
            print("Email cannot be empty.")
        else:
            return email


def get_employee_role():
    while True:
        role = input("Enter employee role: ").strip()
        if role == "":
            print("Role cannot be empty.")
        else:
            return role