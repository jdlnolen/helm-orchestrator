"""Small label-normalization example with static self-checks."""


def normalize_label(value: str) -> str:
    """Trim the value and collapse each whitespace run to a single space."""
    return " ".join(value.split())


if __name__ == "__main__":
    assert normalize_label("release notes") == "release notes"
    assert normalize_label("  release notes  ") == "release notes"
    assert normalize_label("release\t \n  notes") == "release notes"
    assert normalize_label("") == ""
