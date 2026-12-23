from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class EscalationRule:
    name: str
    patterns: tuple[str, ...]


RULES: tuple[EscalationRule, ...] = (
    EscalationRule(
        "service_wide_outage",
        (
            r"\boutage\b",
            r"\b(?:service|platform|app|api|nimbus) down "
            r"(?:for everyone|for all|across|for the whole)\b",
            r"\b(?:service|platform|app|api|nimbus) is "
            r"(?:not |currently |completely |totally ){0,2}"
            r"(?:down|unavailable|offline)\b",
            r"\b(?:platform|app|api|nimbus) (?:is|has been|was) "
            r"(?:down|unavailable|offline)\b",
            r"\b(?:whole|our whole|the whole) (?:team|office|company) "
            r"(?:has been|have been|is|are) unable to\b",
            r"\bnobody (?:in|at) (?:the|our) (?:office|team|company) "
            r"can (?:sign in|log in|access|open)\b",
            r"\b(?:nobody|no one) can (?:sign in|log in|login)\b",
            r"\b(?:nobody|no one) can (?:access|open|use|reach) "
            r"(?:nimbus|the (?:service|platform|app|api))\b",
            r"\b(?:everyone|everybody)\b[^.!?,;]{0,40}"
            r"\b(?:locked out|blocked|unable|cannot|can not|can't)\b",
            r"\ball (?:of )?(?:our|the) users\b[^.!?]{0,60}"
            r"\b(?:blocked|unable|cannot|can not)\b",
            r"\balle\b[^.!?]{0,60}\b(?:nicht|keine)\b[^.!?]{0,20}"
            r"\b(?:anmelden|einloggen|zugreifen|offnen)\b",
            r"\b(?:gerade|jetzt|aktuell) (?:einen )?ausfall\b",
            r"\bausfall(?:s|es)?\b",
            r"\b(?:dienst|service|plattform|app|api|nimbus) ist "
            r"(?:(?:fur (?:uns )?alle|derzeit|aktuell|gerade|komplett) ){0,2}"
            r"(?:ausgefallen|offline|down|nicht erreichbar|nicht verfugbar)\b",
            r"\btoute l'equipe\b[^.!?]{0,60}\b(?:ne peut plus|n'arrive pas|peut pas)\b"
            r"[^.!?]{0,30}\b(?:acceder|se connecter|ouvrir)\b",
            r"\bpersonne ne peut (?:se connecter|acceder|ouvrir)\b",
            r"\bpanne (?:en cours|generale|generalisee)\b",
            r"\bpanne\b",
            r"\btodo el equipo\b[^.!?]{0,60}\b(?:sin poder|no puede|no pueden|no podemos)\b",
            r"\bnadie puede (?:iniciar sesion|acceder|entrar)\b",
            r"\bcaida (?:del servicio|en curso|general)\b",
            r"\bcaida\b",
            r"\b(?:servicio|plataforma|aplicacion|app|api|nimbus) esta "
            r"(?:caid[oa]|fuera de servicio)\b",
        ),
    ),
    EscalationRule(
        "data_exposure",
        (
            r"\banother (?:company|customer|user|team|client)'?s? "
            r"(?:data|invoice|invoices|file|files|document|documents)\b",
            r"\b(?:i|we) can see another (?:company|customer|user|team)\b",
            r"\b(?:see|seeing|saw|view|viewing|shows?|showing|access)\b[^.!?]{0,30}"
            r"\bother (?:companies|customers|clients)'? "
            r"(?:data|invoices|files|documents)\b",
            r"\b(?:someone else|another user) (?:can|could) "
            r"(?:see|access|read) (?:my|our)\b",
            r"\b(?:fremde|andere) (?:daten|rechnungen|dateien|dokumente) "
            r"(?:sichtbar|zu sehen|gesehen)\b",
            r"\b(?:sehe|sehen|sieht)\b[^.!?]{0,30}"
            r"\bfremde[rn]? (?:daten|rechnungen|dateien|dokumente)\b",
            r"\b(?:daten|rechnungen|dateien) (?:einer anderen firma|anderer kunden|"
            r"eines anderen kunden)\b",
            r"\b(?:ein anderer|jemand anderes) (?:kann|konnte) (?:unsere|meine) "
            r"(?:daten|rechnungen|dateien) (?:sehen|zugreifen)\b",
            r"\bdonnees (?:d'une autre entreprise|d'un autre client|d'autres clients|"
            r"d'un autre compte)\b",
            r"\b(?:vois|voit|voyons)\b[^.!?]{0,30}\b(?:factures|fichiers|documents) "
            r"(?:d'une autre entreprise|d'un autre client|d'autres clients)\b",
            r"\b(?:un autre utilisateur|quelqu'un d'autre) (?:peut|pouvait) "
            r"(?:voir|acceder a) (?:mes|nos) (?:donnees|factures)\b",
            r"\bdatos (?:de otra empresa|de otro cliente|de otros clientes|"
            r"de otra cuenta)\b",
            r"\b(?:veo|vemos)\b[^.!?]{0,30}\b(?:facturas|archivos|documentos) "
            r"de (?:otra empresa|otro cliente|otros clientes|otra cuenta)\b",
            r"\b(?:otro usuario|alguien mas) (?:puede|podia) (?:ver|acceder a) "
            r"(?:mis|nuestros) (?:datos|facturas)\b",
        ),
    ),
    EscalationRule(
        "credential_leak",
        (
            r"\b(?:api key|access token|password) (?:is|was|got) "
            r"(?:public|exposed|leaked|committed)\b",
            r"\b(?:api key|access token|password)\b[^.!?]{0,60}\b(?:public|exposed|leaked)\b"
            r"[^.!?]{0,40}\b(?:repo|repository|github|gitlab)\b",
            r"\b(?:leaked|exposed) (?:(?:our|my|the|an|a) )?"
            r"(?:api key|credentials|access token|token|password)\b",
            r"\b(?:api-schlussel|api key|zugriffstoken|passwort)\b[^.!?]{0,70}"
            r"\b(?:offentlich|geleakt|veroe?ffentlicht|public)\b",
            r"\boffentlich(?:es|en|e|er)?\b[^.!?]{0,40}\b(?:repo|repository|github|gitlab)\b",
            r"\b(?:jeton|cle api|mot de passe)\b[^.!?]{0,70}"
            r"\b(?:public|publique(?:ment)?|exposee?|fuite)\b",
            r"\b(?:contrasena|clave api|token)\b[^.!?]{0,70}"
            r"\b(?:publico|publica|expuesta|filtrada)\b",
        ),
    ),
)

QUOTED_LINE = re.compile(r"^\s*>")
QUOTE_HEADER = re.compile(
    r"^\s*(?:on|am|le|el|il)\b.{0,100}\b"
    r"(?:wrote|schrieb(?: (?!ich\b|wir\b)[^:]{1,60})?|ecrit|escribio|scritto)\s*:\s*$"
)
FORWARD_SEPARATOR = re.compile(
    r"^\s*-{2,}\s*(?:original message|forwarded message|ursprungliche nachricht|"
    r"weitergeleitete nachricht|message d'origine|message transfere|"
    r"mensaje original|mensaje reenviado)\s*-{2,}\s*$"
)
CLAUSE_BOUNDARY = re.compile(
    r"[.!?;:,\n]|\b(?:but|however|although|though|aber|jedoch|mais|"
    r"cependant|pero|tuttavia)\b"
)
NEGATIONS = re.compile(
    r"\b(?:no|not|never|without|none|nobody)\b"
    r"|n't\b"
    r"|\b(?:kein|keine|keinen|keinem|keiner|nicht|ohne|nie|niemals)\b"
    r"|\b(?:pas|aucun|aucune|sans|jamais)\b"
    r"|\b(?:ningun|ninguna|ninguno|sin|nunca)\b"
)
RESOLVED = re.compile(
    r"\b(?:fixed|resolved|restored|back online|works again|working again|"
    r"no action needed|behoben|gelost|wieder online|wieder verfugbar|"
    r"resolue?|reglee?|retablie?|resuelt[oa]|arreglad[oa]|solucionad[oa]|ya no)\b"
)
# "Not resolved yet" is an active incident, although it holds both a negation
# and a resolution word.
UNRESOLVED = re.compile(
    r"(?:\bnot|n't|\bnever) (?:\w+ ){0,3}"
    r"(?:fixed|resolved|restored|back online|working again)\b"
    r"|\bnicht (?:\w+ ){0,2}(?:behoben|gelost|wieder online|wieder verfugbar)\b"
    r"|\b(?:pas|jamais) (?:\w+ ){0,3}(?:resolue?|reglee?|retablie?)\b"
    r"|\bno (?:\w+ ){0,3}(?:resuelt[oa]|arreglad[oa]|solucionad[oa])\b"
)
# In "we can't work because of the outage" the negation is a consequence of the
# incident, not a denial of it.
CAUSE_BEFORE_MATCH = re.compile(
    r"(?<!not )(?<!nicht )(?<!pas )(?<!no )"
    r"\b(?:because of|due to|wegen|aufgrund|a cause de|en raison de|"
    r"debido a|a causa de|por)(?: \w+){0,2} $"
)
SINGLE_CUSTOMER = re.compile(
    r"\b(?:one|single|only) (?:customer|user|account|workspace|phone|device)\b"
    r"|\b(?:nur (?:unser|mein) (?:account|konto)|seul compte|un solo usuario)\b"
)
EMBEDDED_NEGATION_TOKENS = (
    "nobody",
    "no one",
    "can not",
    "can't",
    "nicht",
    "keine",
    "sin",
    "no puede",
    "no pueden",
    "no podemos",
)


@dataclass(frozen=True)
class EscalationResult:
    escalate: bool
    rule: str | None
    evidence: str | None


def normalize(text: str) -> str:
    """Casefold, strip accents, and unify apostrophes across the four languages."""
    text = text.casefold().replace("\u2019", "'")
    text = unicodedata.normalize("NFKD", text)
    return "".join(char for char in text if not unicodedata.combining(char))


def strip_quoted_history(text: str) -> str:
    """Remove quoted lines and forwarded threads, keeping replies below a quote."""
    kept: list[str] = []
    in_quoted_block = False
    seen_quoted_line = False
    for line in text.splitlines():
        if QUOTED_LINE.match(line):
            seen_quoted_line = True
            continue
        normalized = normalize(line)
        if QUOTE_HEADER.match(normalized) or FORWARD_SEPARATOR.match(normalized):
            in_quoted_block = True
            seen_quoted_line = False
            continue
        if in_quoted_block:
            # Without ">" markers the end of the old message is unknown, so drop
            # the rest. With them, unquoted text is the customer's new reply.
            if not seen_quoted_line or not line.strip():
                continue
            in_quoted_block = False
        kept.append(line)
    return "\n".join(kept)


def _clause_window(text: str, start: int, end: int) -> str:
    before = text[max(0, start - 100) : start]
    last_boundary = None
    for boundary in CLAUSE_BOUNDARY.finditer(before):
        last_boundary = boundary
    if last_boundary is not None:
        before = before[last_boundary.end() :]

    after = text[end : end + 60]
    first_boundary = CLAUSE_BOUNDARY.search(after)
    if first_boundary is not None:
        after = after[: first_boundary.start()]

    return f"{before}{text[start:end]}{after}"


def check_escalation(text: str) -> EscalationResult:
    """Apply deterministic rules to the new, unquoted part of a ticket."""
    visible_text = normalize(strip_quoted_history(text))

    for rule in RULES:
        for pattern in rule.patterns:
            for match in re.finditer(pattern, visible_text):
                clause = _clause_window(visible_text, match.start(), match.end())
                clause = UNRESOLVED.sub(" ", clause)
                negation_scope = clause
                if any(token in pattern for token in EMBEDDED_NEGATION_TOKENS):
                    negation_scope = clause.replace(match.group(0), " ")
                if CAUSE_BEFORE_MATCH.search(visible_text[: match.start()]):
                    negation_scope = ""
                single_customer = rule.name == "service_wide_outage" and bool(
                    SINGLE_CUSTOMER.search(clause)
                )
                if (
                    NEGATIONS.search(negation_scope)
                    or RESOLVED.search(clause)
                    or single_customer
                ):
                    continue
                return EscalationResult(True, rule.name, match.group(0))

    return EscalationResult(False, None, None)
