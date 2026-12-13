"""CGPA helpers for master's applicants."""


def project_cgpa(cgpa_now: float, credits_done: float, gpa_expected: float, credits_left: float) -> float:
    """Final CGPA = (CGPA now x credits done + expected GPA x credits left) / all credits."""
    total = credits_done + credits_left
    if total <= 0:
        raise ValueError("Total credit hours must be greater than zero")
    return (cgpa_now * credits_done + gpa_expected * credits_left) / total


def cgpa_to_percentage(cgpa: float, scale: float = 4.0) -> float:
    """Default conversion (CGPA / scale x 100). Some universities use their own table."""
    if scale <= 0:
        raise ValueError("CGPA scale must be greater than zero")
    return cgpa / scale * 100
