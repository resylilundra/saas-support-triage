import pytest

from src.escalation import check_escalation, strip_quoted_history


@pytest.mark.parametrize(
    ("text", "expected_rule"),
    [
        ("Our whole team has been unable to open Nimbus since 09:00.", "service_wide_outage"),
        ("Nobody in the office can sign in right now.", "service_wide_outage"),
        ("Is there an outage in progress?", "service_wide_outage"),
        ("All of our users who create tasks are blocked.", "service_wide_outage"),
        ("Seit 8 Uhr können sich bei uns alle nicht mehr anmelden.", "service_wide_outage"),
        ("Gibt es gerade einen Ausfall?", "service_wide_outage"),
        ("Toute l'équipe ne peut plus accéder à Nimbus.", "service_wide_outage"),
        ("Est-ce une panne en cours ?", "service_wide_outage"),
        ("Todo el equipo lleva desde las 9 sin poder acceder.", "service_wide_outage"),
        ("¿Hay una caída del servicio en curso?", "service_wide_outage"),
        ("I can see another company's invoices.", "data_exposure"),
        ("Ich konnte die Rechnungen einer anderen Firma sehen.", "data_exposure"),
        ("Je vois les données d'une autre entreprise.", "data_exposure"),
        ("Veo los datos de otra empresa en la lista.", "data_exposure"),
        ("We committed an API key to a public repository.", "credential_leak"),
        ("Ein API-Schlüssel steht in einem öffentlichen GitHub-Repo.", "credential_leak"),
        ("Un jeton d'accès est dans un canal Slack public.", "credential_leak"),
        ("Subimos una contraseña a un repositorio público.", "credential_leak"),
    ],
)
def test_predefined_incidents_escalate(text, expected_rule):
    result = check_escalation(text)

    assert result.escalate is True
    assert result.rule == expected_rule
    assert result.evidence


@pytest.mark.parametrize(
    "text",
    [
        "I can't sign in after resetting my password; I'm the only one affected.",
        "Since this morning no emails arrive, but my colleagues get theirs.",
        "Could you add a Slack integration?",
        "The service is not down, only the Android app on one phone.",
        "The service is currently down for one customer only.",
        "Es gibt keinen Ausfall, nur mein Handy.",
        "Il n'y a pas de panne chez vous.",
        "No hay caída del servicio, es mi teléfono.",
        "Last week's outage is fixed, thanks.",
        "The export works again now; that issue is resolved.",
        "Where can I see how much storage our plan includes?",
    ],
)
def test_non_incidents_do_not_escalate(text):
    assert check_escalation(text).escalate is False


def test_quoted_history_does_not_escalate():
    text = (
        "Thanks for the fix, the export works again now.\n\n"
        "> On Monday the service was down for everyone.\n"
        "> Please treat this as urgent.\n\n"
        "No action needed.\n"
    )

    result = check_escalation(text)

    assert result.escalate is False
    assert "> On Monday" not in strip_quoted_history(text)


def test_forwarded_thread_header_removes_following_lines():
    text = (
        "Please check the new invoice.\n\n"
        "On 3 November Clara wrote:\n> The service is down for everyone."
    )

    result = check_escalation(text)

    assert result.escalate is False


def test_unrelated_negation_does_not_hide_real_incident():
    result = check_escalation(
        "I don't know who to call, but the service is down for the whole team."
    )

    assert result.escalate is True


@pytest.mark.parametrize(
    ("text", "expected_rule"),
    [
        ("Nobody can log in.", "service_wide_outage"),
        ("Everyone is locked out of Nimbus.", "service_wide_outage"),
        ("Der Dienst ist für alle ausgefallen.", "service_wide_outage"),
        ("Nimbus ist für alle nicht erreichbar.", "service_wide_outage"),
        ("El servicio está caído para todos.", "service_wide_outage"),
        ("Toute l\u2019équipe ne peut plus accéder à Nimbus.", "service_wide_outage"),
        ("We can see other customers' invoices.", "data_exposure"),
        ("Wir sehen fremde Rechnungen.", "data_exposure"),
        ("Je vois les factures d'un autre client.", "data_exposure"),
        ("Veo facturas de otro cliente.", "data_exposure"),
        ("We leaked our API key.", "credential_leak"),
        ("Unser API-Schlüssel wurde veröffentlicht.", "credential_leak"),
        ("Notre clé API est exposée publiquement.", "credential_leak"),
    ],
)
def test_common_incident_phrasings_escalate(text, expected_rule):
    assert check_escalation(text).rule == expected_rule


@pytest.mark.parametrize(
    "text",
    [
        "The outage is not resolved.",
        "The outage has not been fixed yet.",
        "Der Ausfall ist noch nicht behoben.",
        "La panne n'est pas résolue.",
        "La caída no está resuelta.",
        "We can't work because of the outage.",
        "Nothing works because of the outage.",
        "Wir können wegen des Ausfalls nicht arbeiten.",
        "No podemos trabajar debido a la caída.",
    ],
)
def test_unresolved_or_blocking_incident_is_not_treated_as_negated(text):
    assert check_escalation(text).rule == "service_wide_outage"


@pytest.mark.parametrize(
    "text",
    [
        "This is not because of an outage.",
        "Nobody can open the PDF I uploaded.",
        "La caída está resuelta, gracias.",
        "La panne est résolue, merci.",
        "How do I store other customers' invoices?",
        "We have not leaked our API key.",
    ],
)
def test_similar_non_incidents_do_not_escalate(text):
    assert check_escalation(text).escalate is False


@pytest.mark.parametrize(
    "header",
    [
        "On 3 November Clara wrote:",
        "Am 3. November schrieb Clara:",
        "Le 3 novembre, Clara a écrit :",
        "El 3 de noviembre, Clara escribió:",
        "-----Original Message-----",
    ],
)
def test_history_headers_are_stripped_in_every_language(header):
    text = f"Thanks, all good.\n\n{header}\nThere is an outage."

    assert strip_quoted_history(text).strip() == "Thanks, all good."
    assert check_escalation(text).escalate is False


def test_reply_below_quoted_history_still_escalates():
    text = (
        "On Monday Clara wrote:\n> How is it going?\n\n"
        "Nobody in the office can sign in."
    )

    assert strip_quoted_history(text) == "Nobody in the office can sign in."
    assert check_escalation(text).rule == "service_wide_outage"
