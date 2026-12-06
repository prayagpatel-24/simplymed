"""The scrubber runs on real patients' text, so it must remove their details and keep the medical ones."""

from app.pii import scrub

# Only made-up details below.
NOTE = """Patient Name: Jane R. Sample   DOB: March 4, 1948
Member ID: XQZ88812345   Encounter #: 7781234
Address: 42 Maple Street, phone 555.201.3344
Mrs. Sample was seen for pneumonia.
Amoxicillin-clavulanate 875 mg PO BID x 10 days. Take with food.
Acetaminophen 500 mg 1-2 tabs PO q6h PRN pain. Max 3000 mg in 24 hours.
Follow up with Dr. Lee on 01/15/2027 at 10:30 AM. Call 911 for chest pain."""


def test_patient_details_are_removed():
    cleaned, removed = scrub(NOTE)
    for secret in ("Jane", "Sample", "1948", "XQZ88812345", "7781234", "42 Maple", "3344"):
        assert secret not in cleaned, secret
    assert set(removed) >= {"name", "date of birth", "insurance number", "record number",
                            "street address", "phone number"}


def test_medical_details_are_kept():
    cleaned, _ = scrub(NOTE)
    for kept in ("875 mg", "BID x 10 days", "500 mg 1-2 tabs", "q6h PRN", "3000 mg in 24 hours",
                 "Dr. Lee", "01/15/2027", "10:30 AM", "911", "pneumonia"):
        assert kept in cleaned, kept


def test_other_date_of_birth_formats():
    for text in ("Born on 1950-02-03.", "Birthdate 2/3/1950", "Date of Birth: 3 February 1950"):
        cleaned, removed = scrub(text)
        assert "1950" not in cleaned and removed == ["date of birth"], text


def test_title_names_but_not_doctors():
    cleaned, _ = scrub("Mr. John O'Neil should see Dr. Patel. Ms. Rivera will call.")
    assert "John" not in cleaned and "Rivera" not in cleaned
    assert "Dr. Patel" in cleaned


def test_plain_instructions_are_untouched():
    text = "Metformin 500 mg by mouth 2 times a day with meals. Check blood sugar every morning."
    assert scrub(text) == (text, [])


def test_everyday_phrases_are_not_addresses():
    text = "Do not drive for 24 hours. Wait 2 hours before you drive. See Dr. Lee in 2 weeks with Dr. Shah."
    assert scrub(text) == (text, [])


def test_scrubbing_twice_changes_nothing_more():
    # A language switch sends the already-cleaned text again.
    once, removed = scrub(NOTE)
    assert removed
    assert scrub(once) == (once, [])
