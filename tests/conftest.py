"""Shared test fixtures for the Requirements Analysis Agent tests."""

import pytest

from src.state import RequirementsState


@pytest.fixture
def sample_text_state() -> dict:
    """A minimal state dict for text input testing."""
    return {
        "raw_input": (
            "The system should allow users to register with email and password. "
            "Users must be able to reset their password via email link. "
            "The dashboard should load quickly. "
            "Admin users can view all user activity logs."
        ),
    }


@pytest.fixture
def sample_requirements() -> list[dict]:
    """A list of sample structured requirements for quality check testing."""
    return [
        {
            "req_id": "REQ-001",
            "title": "User Registration",
            "description": "The system shall allow users to register with email and password.",
            "priority": "high",
            "acceptance_criteria": [
                "Given a valid email and password, when the user submits the registration form, then a new account is created.",
                "Given an already registered email, when the user submits the registration form, then an error message is displayed.",
            ],
            "type": "functional",
            "category": "authentication",
        },
        {
            "req_id": "REQ-002",
            "title": "Password Reset",
            "description": "The system shall allow users to reset their password via email link.",
            "priority": "high",
            "acceptance_criteria": [
                "Given a registered email, when the user requests a password reset, then a reset link is sent to their email.",
                "Given a valid reset link, when the user submits a new password, then the password is updated.",
            ],
            "type": "functional",
            "category": "authentication",
        },
        {
            "req_id": "REQ-003",
            "title": "Dashboard Load Time",
            "description": "The dashboard should load quickly.",
            "priority": "medium",
            "acceptance_criteria": [
                "The dashboard loads within an acceptable time frame.",
            ],
            "type": "non_functional",
            "category": "performance",
        },
        {
            "req_id": "REQ-004",
            "title": "Admin Activity Logs",
            "description": "Admin users can view all user activity logs.",
            "priority": "medium",
            "acceptance_criteria": [
                "Given an admin user, when they navigate to the activity logs page, then all user activities are displayed.",
                "Given a non-admin user, when they attempt to access activity logs, then access is denied.",
            ],
            "type": "functional",
            "category": "reporting",
        },
    ]


@pytest.fixture
def sample_quality_state(sample_requirements) -> dict:
    """A state dict with requirements and quality issues for quality_merge testing."""
    return {
        "requirements": sample_requirements,
        "ambiguity_issues": [
            {
                "req_id": "REQ-003",
                "issue_type": "ambiguity",
                "severity": "error",
                "description": "The term 'quickly' is vague and untestable. No specific load time is defined.",
                "suggestion": "Specify an exact load time, e.g., 'The dashboard shall load within 2 seconds under normal network conditions.'",
            },
            {
                "req_id": "REQ-003",
                "issue_type": "ambiguity",
                "severity": "warning",
                "description": "Uses 'should' instead of 'shall', making it unclear if this is mandatory.",
                "suggestion": "Replace 'should' with 'shall' to indicate a mandatory requirement.",
            },
        ],
        "conflict_issues": [],
        "completeness_issues": [
            {
                "req_id": "GENERAL",
                "issue_type": "incomplete",
                "severity": "warning",
                "description": "No security requirements specified (encryption, data protection).",
                "suggestion": "Add requirements for data encryption at rest and in transit, and define security policies.",
            },
            {
                "req_id": "REQ-001",
                "issue_type": "incomplete",
                "severity": "info",
                "description": "No password complexity requirements specified.",
                "suggestion": "Add password policy requirements (minimum length, special characters, etc.).",
            },
        ],
    }
