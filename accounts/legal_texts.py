from datetime import date

from .models import LegalTextsAcceptance

LEGAL_TEXTS_UPDATED_ON = date(2027, 1, 2)


def record_acceptance(user):
    LegalTextsAcceptance.objects.get_or_create(user=user, texts_updated_on=LEGAL_TEXTS_UPDATED_ON)


def must_accept_legal_texts(user):
    if not user.is_authenticated:
        return False
    has_accepted = LegalTextsAcceptance.objects.filter(user=user, texts_updated_on=LEGAL_TEXTS_UPDATED_ON).exists()
    return not has_accepted
