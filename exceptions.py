class AppException(Exception):

    status_code = 500

    def __init__(self, detail: str):
        self.detail = detail
        super().__init__(detail)

class EmployeeHasTasksError(AppException):
    status_code = 409

class EmployeeNotFoundError(AppException):
    status_code = 404

class TaskNotFoundError(AppException):
    status_code = 404

class TaskUpdateError(AppException):
    status_code = 409

class TaskEmptyUpdateError(AppException):
    status_code = 400

class EmployeeEmailAlreadyExistsError(AppException):
    status_code = 409

class EmployeeEmptyUpdateError(AppException):
    status_code = 400

class EmployeeDeleteError(AppException):
    status_code = 409

class TaskCreateError(AppException):
    status_code = 409

class TaskDeleteError(AppException):
    status_code = 409

class UserEmailAlreadyExistsError(AppException):
    status_code = 409

class UnauthorizedUserError(AppException):
    status_code = 401