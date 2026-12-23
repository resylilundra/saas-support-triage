"""Article bodies for the fictional Nimbus knowledge base.

Every language version of a topic must state the same facts. Headings name the
topic because retrieval indexes section text without the article title.
"""

BODIES: dict[str, dict[str, str]] = {
    "login_sso": {
        "en": """## Sign in to Nimbus

Open the Nimbus sign-in page and enter your work email. Then enter your password, or choose "Continue with SSO" if your company uses single sign-on. After 10 failed attempts the account is locked for 15 minutes and then unlocks by itself.

## Set up single sign-on (SSO)

A workspace owner opens Settings > Security > Single sign-on, pastes the SAML metadata URL from the identity provider, and selects "Test connection". Turn on "Require SSO" only after the test succeeds.

## Fix sign-in that fails after the identity provider redirect

1. Try again in a private browser window to rule out an old session.
2. Check that the email at the identity provider matches the email in Nimbus exactly.
3. Ask an owner to compare the callback URL at the identity provider with the one shown in Settings > Security, and to check that the certificate has not expired.
4. Owners can still enter with the "Owner sign-in" link while SSO is broken.

## Lost two-step verification device

Use one of your saved recovery codes. Without a code, an owner can reset two-step verification under Settings > Members.

## Contact support about sign-in

Send the time of the attempt, the email address, and the error text. Never send passwords or codes.""",
        "de": """## Bei Nimbus anmelden

Öffnen Sie die Nimbus-Anmeldeseite und geben Sie Ihre geschäftliche E-Mail-Adresse ein. Geben Sie danach Ihr Passwort ein oder wählen Sie „Weiter mit SSO“, wenn Ihr Unternehmen Single Sign-on verwendet. Nach 10 fehlgeschlagenen Versuchen wird das Konto für 15 Minuten gesperrt und danach automatisch entsperrt.

## Single Sign-on (SSO) einrichten

Ein Inhaber des Arbeitsbereichs öffnet Einstellungen > Sicherheit > Single Sign-on, fügt die SAML-Metadaten-URL des Identitätsanbieters ein und wählt „Verbindung testen“. Aktivieren Sie „SSO erzwingen“ erst, wenn der Test erfolgreich war.

## Anmeldung schlägt nach der Rückleitung vom Identitätsanbieter fehl

1. Versuchen Sie es in einem privaten Browserfenster, um eine alte Sitzung auszuschließen.
2. Prüfen Sie, ob die E-Mail-Adresse beim Identitätsanbieter genau mit der in Nimbus übereinstimmt.
3. Bitten Sie einen Inhaber, die Callback-URL beim Identitätsanbieter mit der unter Einstellungen > Sicherheit angezeigten zu vergleichen und zu prüfen, ob das Zertifikat noch gültig ist.
4. Inhaber können sich bei einer SSO-Störung weiterhin über den Link „Inhaber-Anmeldung“ anmelden.

## Gerät für die Zwei-Faktor-Anmeldung verloren

Verwenden Sie einen Ihrer gespeicherten Wiederherstellungscodes. Ohne Code kann ein Inhaber die Zwei-Faktor-Anmeldung unter Einstellungen > Mitglieder zurücksetzen.

## Support zur Anmeldung kontaktieren

Senden Sie den Zeitpunkt des Versuchs, die E-Mail-Adresse und den Fehlertext. Senden Sie niemals Passwörter oder Codes.""",
        "fr": """## Se connecter à Nimbus

Ouvrez la page de connexion Nimbus et saisissez votre adresse e-mail professionnelle. Saisissez ensuite votre mot de passe, ou choisissez « Continuer avec le SSO » si votre entreprise utilise l'authentification unique. Après 10 échecs, le compte est verrouillé pendant 15 minutes, puis se déverrouille automatiquement.

## Configurer l'authentification unique (SSO)

Un propriétaire de l'espace ouvre Paramètres > Sécurité > Authentification unique, colle l'URL des métadonnées SAML du fournisseur d'identité et choisit « Tester la connexion ». N'activez « Exiger le SSO » qu'après un test réussi.

## Corriger une connexion qui échoue au retour du fournisseur d'identité

1. Réessayez dans une fenêtre de navigation privée pour écarter une ancienne session.
2. Vérifiez que l'adresse e-mail chez le fournisseur d'identité est identique à celle de Nimbus.
3. Demandez à un propriétaire de comparer l'URL de rappel chez le fournisseur avec celle affichée dans Paramètres > Sécurité, et de vérifier que le certificat n'a pas expiré.
4. Les propriétaires peuvent toujours entrer par le lien « Connexion propriétaire » si le SSO est en panne.

## Appareil de validation en deux étapes perdu

Utilisez l'un de vos codes de récupération. Sans code, un propriétaire peut réinitialiser la validation en deux étapes dans Paramètres > Membres.

## Contacter l'assistance pour la connexion

Envoyez l'heure de la tentative, l'adresse e-mail et le texte de l'erreur. N'envoyez jamais de mot de passe ni de code.""",
        "es": """## Iniciar sesión en Nimbus

Abra la página de inicio de sesión de Nimbus e introduzca su correo de trabajo. Después introduzca su contraseña o elija «Continuar con SSO» si su empresa usa el inicio de sesión único. Tras 10 intentos fallidos, la cuenta se bloquea durante 15 minutos y luego se desbloquea sola.

## Configurar el inicio de sesión único (SSO)

Un propietario del espacio abre Configuración > Seguridad > Inicio de sesión único, pega la URL de metadatos SAML del proveedor de identidad y elige «Probar conexión». Active «Exigir SSO» solo cuando la prueba funcione.

## Corregir un inicio de sesión que falla al volver del proveedor de identidad

1. Pruebe en una ventana privada del navegador para descartar una sesión antigua.
2. Compruebe que el correo del proveedor de identidad coincide exactamente con el de Nimbus.
3. Pida a un propietario que compare la URL de retorno del proveedor con la que aparece en Configuración > Seguridad y que compruebe que el certificado no ha caducado.
4. Los propietarios pueden entrar con el enlace «Acceso de propietario» mientras el SSO no funcione.

## Dispositivo de verificación en dos pasos perdido

Use uno de sus códigos de recuperación guardados. Sin código, un propietario puede restablecer la verificación en dos pasos en Configuración > Miembros.

## Contactar con soporte sobre el inicio de sesión

Envíe la hora del intento, el correo y el texto del error. Nunca envíe contraseñas ni códigos.""",
    },
    "password_reset": {
        "en": """## Reset a forgotten password

1. On the Nimbus sign-in page, select "Forgot password".
2. Enter your work email and select "Send link".
3. Open the link in the email and choose a new password with at least 12 characters.

The link works once and is valid for 60 minutes. Changing the password signs you out on all other devices.

## Reset link expired or already used

Request a new link on the sign-in page. Only the newest link works, so ignore older emails. Open it in a normal browser, because some email security tools open links in advance and use them up. If that happens, copy the address into the browser yourself.

## No password reset email arrives

1. Wait two minutes before requesting another email.
2. Look in the spam folder for a message from no-reply@nimbus.example.
3. Check that you entered the email address used for your Nimbus account.
4. Ask your IT team to allow the sender if company filters block it.

## Password reset for SSO and for other members

If your company requires single sign-on, you have no Nimbus password: reset it at your identity provider. A workspace owner can send a reset link to a member under Settings > Members, but can never see passwords.

## Contact support about a password reset

Send the email address and the time of the last request. Never send a password or the reset link.""",
        "de": """## Vergessenes Passwort zurücksetzen

1. Wählen Sie auf der Nimbus-Anmeldeseite „Passwort vergessen“.
2. Geben Sie Ihre geschäftliche E-Mail-Adresse ein und wählen Sie „Link senden“.
3. Öffnen Sie den Link in der E-Mail und legen Sie ein neues Passwort mit mindestens 12 Zeichen fest.

Der Link funktioniert einmal und ist 60 Minuten gültig. Nach der Änderung werden Sie auf allen anderen Geräten abgemeldet.

## Link zum Zurücksetzen abgelaufen oder bereits verwendet

Fordern Sie auf der Anmeldeseite einen neuen Link an. Nur der neueste Link funktioniert, ignorieren Sie daher ältere E-Mails. Öffnen Sie ihn in einem normalen Browser, denn manche E-Mail-Sicherheitsprogramme öffnen Links vorab und verbrauchen sie dadurch. Kopieren Sie die Adresse in diesem Fall selbst in den Browser.

## Keine E-Mail zum Zurücksetzen des Passworts erhalten

1. Warten Sie zwei Minuten, bevor Sie eine weitere E-Mail anfordern.
2. Suchen Sie im Spam-Ordner nach einer Nachricht von no-reply@nimbus.example.
3. Prüfen Sie, ob Sie die E-Mail-Adresse Ihres Nimbus-Kontos eingegeben haben.
4. Bitten Sie Ihre IT-Abteilung, den Absender freizugeben, falls Firmenfilter ihn blockieren.

## Passwort bei SSO und für andere Mitglieder zurücksetzen

Wenn Ihr Unternehmen Single Sign-on erzwingt, haben Sie kein Nimbus-Passwort: Setzen Sie es beim Identitätsanbieter zurück. Ein Inhaber kann einem Mitglied unter Einstellungen > Mitglieder einen Link senden, sieht aber niemals Passwörter.

## Support zum Passwort kontaktieren

Senden Sie die E-Mail-Adresse und den Zeitpunkt der letzten Anforderung. Senden Sie niemals ein Passwort oder den Link.""",
        "fr": """## Réinitialiser un mot de passe oublié

1. Sur la page de connexion Nimbus, choisissez « Mot de passe oublié ».
2. Saisissez votre adresse e-mail professionnelle et choisissez « Envoyer le lien ».
3. Ouvrez le lien reçu par e-mail et choisissez un nouveau mot de passe d'au moins 12 caractères.

Le lien fonctionne une seule fois et reste valable 60 minutes. Le changement vous déconnecte de tous vos autres appareils.

## Lien de réinitialisation expiré ou déjà utilisé

Demandez un nouveau lien sur la page de connexion. Seul le lien le plus récent fonctionne : ignorez les anciens e-mails. Ouvrez-le dans un navigateur normal, car certains outils de sécurité ouvrent les liens à l'avance et les rendent inutilisables. Dans ce cas, copiez vous-même l'adresse dans le navigateur.

## Aucun e-mail de réinitialisation du mot de passe

1. Attendez deux minutes avant de demander un autre e-mail.
2. Cherchez dans les courriers indésirables un message de no-reply@nimbus.example.
3. Vérifiez que vous avez saisi l'adresse de votre compte Nimbus.
4. Demandez à votre service informatique d'autoriser l'expéditeur si un filtre le bloque.

## Mot de passe avec le SSO et pour les autres membres

Si votre entreprise exige l'authentification unique, vous n'avez pas de mot de passe Nimbus : réinitialisez-le chez votre fournisseur d'identité. Un propriétaire peut envoyer un lien à un membre dans Paramètres > Membres, mais ne voit jamais les mots de passe.

## Contacter l'assistance pour un mot de passe

Envoyez l'adresse e-mail et l'heure de la dernière demande. N'envoyez jamais le mot de passe ni le lien.""",
        "es": """## Restablecer una contraseña olvidada

1. En la página de inicio de sesión de Nimbus, elija «He olvidado mi contraseña».
2. Introduzca su correo de trabajo y elija «Enviar enlace».
3. Abra el enlace del correo y elija una contraseña nueva de al menos 12 caracteres.

El enlace funciona una sola vez y es válido durante 60 minutos. El cambio cierra su sesión en todos los demás dispositivos.

## Enlace para restablecer caducado o ya usado

Solicite un enlace nuevo en la página de inicio de sesión. Solo funciona el más reciente, así que ignore los correos anteriores. Ábralo en un navegador normal, porque algunas herramientas de seguridad abren los enlaces por adelantado y los gastan. En ese caso, copie usted mismo la dirección en el navegador.

## No llega el correo para restablecer la contraseña

1. Espere dos minutos antes de solicitar otro correo.
2. Busque en la carpeta de spam un mensaje de no-reply@nimbus.example.
3. Compruebe que introdujo el correo de su cuenta de Nimbus.
4. Pida a su equipo de informática que autorice el remitente si un filtro lo bloquea.

## Contraseña con SSO y para otros miembros

Si su empresa exige el inicio de sesión único, no tiene contraseña de Nimbus: restablézcala en su proveedor de identidad. Un propietario puede enviar un enlace a un miembro en Configuración > Miembros, pero nunca puede ver las contraseñas.

## Contactar con soporte sobre la contraseña

Envíe el correo y la hora de la última solicitud. Nunca envíe la contraseña ni el enlace.""",
    },
    "billing_invoices": {
        "en": """## Find and download invoices

Owners and billing admins open Settings > Billing > Invoices. Select an invoice to see its line items, or "Download PDF" to save it. A new invoice is created on each renewal date.

## Invoice total differs from the plan price

Open the invoice and check the line items for these common reasons:

1. Seats added during the billing period are charged for the remaining days.
2. Tax is added according to the billing address.
3. A discount has ended.

## Update the payment card, billing address, or billing email

Open Settings > Billing > Payment details, change the entry, and save. Changes apply to future invoices only; issued invoices cannot be edited.

## Failed invoice payment

Nimbus tries the card again after 3 days and after 7 days. Update the card and select "Pay now" to settle the invoice immediately. After 14 unpaid days the workspace becomes read-only, but no data is deleted.

## Contact support about a charge

If you see two charges, first check whether they belong to different invoice numbers. If the same invoice was charged twice, send support the invoice number, the date, and the amount. Never send full card numbers. Support decides on refunds after reviewing the invoice.""",
        "de": """## Rechnungen finden und herunterladen

Inhaber und Abrechnungsadministratoren öffnen Einstellungen > Abrechnung > Rechnungen. Wählen Sie eine Rechnung, um die Positionen zu sehen, oder „PDF herunterladen“, um sie zu speichern. An jedem Verlängerungstag wird eine neue Rechnung erstellt.

## Rechnungsbetrag weicht vom Tarifpreis ab

Öffnen Sie die Rechnung und prüfen Sie die Positionen auf diese häufigen Gründe:

1. Plätze, die während des Abrechnungszeitraums hinzukamen, werden für die restlichen Tage berechnet.
2. Je nach Rechnungsadresse kommen Steuern hinzu.
3. Ein Rabatt ist ausgelaufen.

## Zahlungskarte, Rechnungsadresse oder Rechnungs-E-Mail ändern

Öffnen Sie Einstellungen > Abrechnung > Zahlungsdaten, ändern Sie den Eintrag und speichern Sie. Änderungen gelten nur für künftige Rechnungen; bereits ausgestellte Rechnungen können nicht bearbeitet werden.

## Fehlgeschlagene Zahlung einer Rechnung

Nimbus versucht die Abbuchung nach 3 und nach 7 Tagen erneut. Aktualisieren Sie die Karte und wählen Sie „Jetzt bezahlen“, um die Rechnung sofort zu begleichen. Nach 14 unbezahlten Tagen ist der Arbeitsbereich nur noch lesbar, es werden aber keine Daten gelöscht.

## Support zu einer Abbuchung kontaktieren

Wenn Sie zwei Abbuchungen sehen, prüfen Sie zuerst, ob sie zu verschiedenen Rechnungsnummern gehören. Wurde dieselbe Rechnung doppelt abgebucht, senden Sie dem Support Rechnungsnummer, Datum und Betrag. Senden Sie niemals vollständige Kartennummern. Über Erstattungen entscheidet der Support nach Prüfung der Rechnung.""",
        "fr": """## Trouver et télécharger les factures

Les propriétaires et les administrateurs de facturation ouvrent Paramètres > Facturation > Factures. Sélectionnez une facture pour voir ses lignes, ou « Télécharger le PDF » pour l'enregistrer. Une nouvelle facture est créée à chaque date de renouvellement.

## Le total de la facture diffère du prix du forfait

Ouvrez la facture et vérifiez les lignes. Les raisons courantes sont :

1. Les places ajoutées pendant la période sont facturées pour les jours restants.
2. Les taxes dépendent de l'adresse de facturation.
3. Une remise est arrivée à son terme.

## Modifier la carte de paiement, l'adresse ou l'e-mail de facturation

Ouvrez Paramètres > Facturation > Informations de paiement, modifiez l'élément et enregistrez. Les changements s'appliquent uniquement aux prochaines factures ; une facture émise ne peut pas être modifiée.

## Échec du paiement d'une facture

Nimbus réessaie la carte après 3 jours, puis après 7 jours. Mettez la carte à jour et choisissez « Payer maintenant » pour régler immédiatement. Après 14 jours sans paiement, l'espace passe en lecture seule, mais aucune donnée n'est supprimée.

## Contacter l'assistance pour un prélèvement

Si vous voyez deux prélèvements, vérifiez d'abord s'ils correspondent à des numéros de facture différents. Si la même facture a été débitée deux fois, envoyez à l'assistance le numéro de facture, la date et le montant. N'envoyez jamais un numéro de carte complet. L'assistance décide d'un remboursement après examen de la facture.""",
        "es": """## Encontrar y descargar facturas

Los propietarios y administradores de facturación abren Configuración > Facturación > Facturas. Seleccione una factura para ver sus conceptos o «Descargar PDF» para guardarla. En cada fecha de renovación se crea una factura nueva.

## El total de la factura no coincide con el precio del plan

Abra la factura y revise los conceptos. Los motivos habituales son:

1. Las plazas añadidas durante el periodo se cobran por los días restantes.
2. Se añaden impuestos según la dirección de facturación.
3. Un descuento ha terminado.

## Cambiar la tarjeta, la dirección o el correo de facturación

Abra Configuración > Facturación > Datos de pago, cambie el dato y guarde. Los cambios se aplican solo a facturas futuras; las facturas emitidas no se pueden editar.

## Pago de factura fallido

Nimbus vuelve a intentar el cobro a los 3 días y a los 7 días. Actualice la tarjeta y elija «Pagar ahora» para pagar la factura de inmediato. Tras 14 días sin pago, el espacio pasa a ser de solo lectura, pero no se borra ningún dato.

## Contactar con soporte sobre un cobro

Si ve dos cobros, compruebe primero si corresponden a números de factura distintos. Si la misma factura se cobró dos veces, envíe a soporte el número de factura, la fecha y el importe. Nunca envíe el número completo de la tarjeta. Soporte decide sobre los reembolsos después de revisar la factura.""",
    },
    "data_export": {
        "en": """## Export a dashboard as CSV or PDF

1. Open the dashboard and set the filters and date range you need.
2. Select the menu in the top right corner and choose "Export".
3. Choose CSV or PDF and select "Download".

The file contains only the rows that match the current filters.

## Export stops or the downloaded file has missing rows

1. Clear all filters, check the date range, and export again.
2. Direct downloads contain at most 50,000 rows. For more, choose "Send by email"; the emailed download link is valid for 24 hours.
3. If the export still stops, split it into shorter date ranges and keep the browser tab open until it finishes.
4. Compare the row count shown on the dashboard with the number of rows in the file.

## Export button is missing: export permissions

Owners, admins, and editors can export. Viewers and guests can export only if an owner turns on "Allow viewers to export" under Settings > Data.

## Export the whole workspace

A workspace owner opens Settings > Data > Export workspace. Nimbus prepares a ZIP file with documents, tasks, and invoices and sends a link by email.

## Contact support about an export

Send the dashboard name, the time of the export, the filters used, and both row counts. Do not attach the exported customer data.""",
        "de": """## Dashboard als CSV oder PDF exportieren

1. Öffnen Sie das Dashboard und stellen Sie die gewünschten Filter und den Zeitraum ein.
2. Öffnen Sie das Menü oben rechts und wählen Sie „Exportieren“.
3. Wählen Sie CSV oder PDF und dann „Herunterladen“.

Die Datei enthält nur die Zeilen, die zu den aktuellen Filtern passen.

## Export bricht ab oder in der heruntergeladenen Datei fehlen Zeilen

1. Entfernen Sie alle Filter, prüfen Sie den Zeitraum und exportieren Sie erneut.
2. Direkte Downloads enthalten höchstens 50.000 Zeilen. Wählen Sie für mehr Zeilen „Per E-Mail senden“; der Link in der E-Mail ist 24 Stunden gültig.
3. Bricht der Export weiterhin ab, teilen Sie ihn in kürzere Zeiträume auf und lassen Sie den Browser-Tab bis zum Ende geöffnet.
4. Vergleichen Sie die im Dashboard angezeigte Zeilenzahl mit der Zeilenzahl der Datei.

## Export-Schaltfläche fehlt: Exportberechtigungen

Inhaber, Administratoren und Bearbeiter können exportieren. Betrachter und Gäste können es nur, wenn ein Inhaber unter Einstellungen > Daten „Export für Betrachter erlauben“ aktiviert.

## Gesamten Arbeitsbereich exportieren

Ein Inhaber öffnet Einstellungen > Daten > Arbeitsbereich exportieren. Nimbus erstellt eine ZIP-Datei mit Dokumenten, Aufgaben und Rechnungen und sendet einen Link per E-Mail.

## Support zu einem Export kontaktieren

Senden Sie den Namen des Dashboards, den Zeitpunkt des Exports, die verwendeten Filter und beide Zeilenzahlen. Hängen Sie keine exportierten Kundendaten an.""",
        "fr": """## Exporter un tableau de bord en CSV ou PDF

1. Ouvrez le tableau de bord et réglez les filtres et la période souhaités.
2. Ouvrez le menu en haut à droite et choisissez « Exporter ».
3. Choisissez CSV ou PDF, puis « Télécharger ».

Le fichier contient uniquement les lignes qui correspondent aux filtres actuels.

## L'export s'arrête ou le fichier téléchargé contient des lignes manquantes

1. Supprimez tous les filtres, vérifiez la période et relancez l'export.
2. Un téléchargement direct contient au maximum 50 000 lignes. Au-delà, choisissez « Envoyer par e-mail » ; le lien reçu est valable 24 heures.
3. Si l'export s'arrête encore, divisez-le en périodes plus courtes et gardez l'onglet ouvert jusqu'à la fin.
4. Comparez le nombre de lignes affiché sur le tableau de bord avec celui du fichier.

## Bouton d'export absent : autorisations d'export

Les propriétaires, administrateurs et éditeurs peuvent exporter. Les lecteurs et invités ne le peuvent que si un propriétaire active « Autoriser l'export pour les lecteurs » dans Paramètres > Données.

## Exporter tout l'espace de travail

Un propriétaire ouvre Paramètres > Données > Exporter l'espace. Nimbus prépare un fichier ZIP avec les documents, les tâches et les factures, puis envoie un lien par e-mail.

## Contacter l'assistance pour un export

Envoyez le nom du tableau de bord, l'heure de l'export, les filtres utilisés et les deux nombres de lignes. Ne joignez pas les données client exportées.""",
        "es": """## Exportar un panel en CSV o PDF

1. Abra el panel y ajuste los filtros y el intervalo de fechas que necesite.
2. Abra el menú de la esquina superior derecha y elija «Exportar».
3. Elija CSV o PDF y después «Descargar».

El archivo contiene solo las filas que coinciden con los filtros actuales.

## La exportación se detiene o el archivo descargado tiene filas faltantes

1. Quite todos los filtros, revise el intervalo de fechas y exporte de nuevo.
2. Las descargas directas contienen como máximo 50.000 filas. Para más filas, elija «Enviar por correo»; el enlace recibido es válido durante 24 horas.
3. Si la exportación sigue deteniéndose, divídala en intervalos más cortos y mantenga abierta la pestaña hasta que termine.
4. Compare el número de filas que muestra el panel con el del archivo.

## Falta el botón de exportar: permisos de exportación

Los propietarios, administradores y editores pueden exportar. Los lectores e invitados solo pueden hacerlo si un propietario activa «Permitir exportar a lectores» en Configuración > Datos.

## Exportar todo el espacio de trabajo

Un propietario abre Configuración > Datos > Exportar espacio. Nimbus prepara un archivo ZIP con documentos, tareas y facturas y envía un enlace por correo.

## Contactar con soporte sobre una exportación

Envíe el nombre del panel, la hora de la exportación, los filtros usados y ambos números de filas. No adjunte los datos de clientes exportados.""",
    },
    "api_rate_limits": {
        "en": """## Nimbus API rate limits

The REST API allows 100 requests per minute for each workspace. All API keys and integrations in the workspace share this limit. At most 10 requests may run at the same time.

## HTTP 429 responses despite low request volume

1. Open Settings > Developer > Usage to see which API key sends the most requests, because another integration may be using up the shared limit.
2. Check for short bursts: more than 10 parallel requests cause a 429 even when the total per minute is low.
3. Read the response headers. "X-RateLimit-Remaining" shows the requests left, and "Retry-After" shows how many seconds to wait.
4. Make sure that failed requests are not repeated immediately, since every retry counts towards the limit.

## Retry API requests safely

Wait for the time in "Retry-After", then double the waiting time after each further failure and stop after 5 attempts. Send an "Idempotency-Key" header with write requests so that a retry does not create duplicates. Use the batch endpoint to send up to 100 items in one request.

## Create or revoke an API key

Admins open Settings > Developer > API keys. A new key is shown only once. Revoke a key immediately if it may have been seen by others.

## Contact support about API limits

Send the request ID, the time, and the endpoint. Never send the API key.""",
        "de": """## Ratenlimits der Nimbus-API

Die REST-API erlaubt 100 Anfragen pro Minute für jeden Arbeitsbereich. Alle API-Schlüssel und Integrationen des Arbeitsbereichs teilen sich dieses Limit. Höchstens 10 Anfragen dürfen gleichzeitig laufen.

## HTTP-429-Antworten trotz geringem Anfragevolumen

1. Öffnen Sie Einstellungen > Entwickler > Nutzung und prüfen Sie, welcher API-Schlüssel die meisten Anfragen sendet, denn eine andere Integration kann das gemeinsame Limit verbrauchen.
2. Achten Sie auf kurze Spitzen: Mehr als 10 parallele Anfragen führen zu einem 429, auch wenn die Summe pro Minute niedrig ist.
3. Lesen Sie die Antwort-Header. „X-RateLimit-Remaining“ zeigt die verbleibenden Anfragen, „Retry-After“ die Wartezeit in Sekunden.
4. Stellen Sie sicher, dass fehlgeschlagene Anfragen nicht sofort wiederholt werden, denn jede Wiederholung zählt zum Limit.

## API-Anfragen sicher wiederholen

Warten Sie die Zeit aus „Retry-After“ ab, verdoppeln Sie die Wartezeit nach jedem weiteren Fehler und hören Sie nach 5 Versuchen auf. Senden Sie bei Schreibanfragen den Header „Idempotency-Key“, damit eine Wiederholung keine Duplikate erzeugt. Über den Batch-Endpunkt senden Sie bis zu 100 Elemente in einer Anfrage.

## API-Schlüssel erstellen oder widerrufen

Administratoren öffnen Einstellungen > Entwickler > API-Schlüssel. Ein neuer Schlüssel wird nur einmal angezeigt. Widerrufen Sie einen Schlüssel sofort, wenn andere ihn gesehen haben könnten.

## Support zu API-Limits kontaktieren

Senden Sie die Anfrage-ID, den Zeitpunkt und den Endpunkt. Senden Sie niemals den API-Schlüssel.""",
        "fr": """## Limites de débit de l'API Nimbus

L'API REST autorise 100 requêtes par minute pour chaque espace de travail. Toutes les clés API et intégrations de l'espace partagent cette limite. Au maximum 10 requêtes peuvent s'exécuter en même temps.

## Réponses HTTP 429 malgré un faible volume de requêtes

1. Ouvrez Paramètres > Développeur > Utilisation pour voir quelle clé API envoie le plus de requêtes, car une autre intégration peut consommer la limite commune.
2. Recherchez les pics courts : plus de 10 requêtes parallèles provoquent une erreur 429 même si le total par minute est faible.
3. Lisez les en-têtes de réponse. « X-RateLimit-Remaining » indique les requêtes restantes et « Retry-After » le nombre de secondes à attendre.
4. Vérifiez que les requêtes échouées ne sont pas relancées immédiatement, car chaque nouvelle tentative compte.

## Relancer les requêtes API sans risque

Attendez la durée indiquée par « Retry-After », doublez l'attente après chaque nouvel échec et arrêtez après 5 tentatives. Envoyez l'en-tête « Idempotency-Key » avec les requêtes d'écriture pour éviter les doublons. Le point d'accès par lot accepte jusqu'à 100 éléments par requête.

## Créer ou révoquer une clé API

Les administrateurs ouvrent Paramètres > Développeur > Clés API. Une nouvelle clé n'est affichée qu'une seule fois. Révoquez immédiatement une clé que d'autres personnes ont pu voir.

## Contacter l'assistance pour les limites de l'API

Envoyez l'identifiant de la requête, l'heure et le point d'accès. N'envoyez jamais la clé API.""",
        "es": """## Límites de uso de la API de Nimbus

La API REST permite 100 solicitudes por minuto para cada espacio de trabajo. Todas las claves API e integraciones del espacio comparten este límite. Como máximo pueden ejecutarse 10 solicitudes a la vez.

## Respuestas HTTP 429 con un volumen de solicitudes bajo

1. Abra Configuración > Desarrollador > Uso para ver qué clave API envía más solicitudes, porque otra integración puede estar agotando el límite compartido.
2. Busque picos cortos: más de 10 solicitudes paralelas provocan un 429 aunque el total por minuto sea bajo.
3. Lea las cabeceras de la respuesta. «X-RateLimit-Remaining» muestra las solicitudes restantes y «Retry-After» los segundos de espera.
4. Asegúrese de que las solicitudes fallidas no se repiten de inmediato, porque cada reintento cuenta para el límite.

## Reintentar solicitudes de la API con seguridad

Espere el tiempo indicado en «Retry-After», duplique la espera después de cada nuevo fallo y pare tras 5 intentos. Envíe la cabecera «Idempotency-Key» en las solicitudes de escritura para que un reintento no cree duplicados. El punto de acceso por lotes admite hasta 100 elementos por solicitud.

## Crear o revocar una clave API

Los administradores abren Configuración > Desarrollador > Claves API. Una clave nueva se muestra una sola vez. Revoque de inmediato una clave que otras personas hayan podido ver.

## Contactar con soporte sobre los límites de la API

Envíe el identificador de la solicitud, la hora y el punto de acceso. Nunca envíe la clave API.""",
    },
    "user_roles": {
        "en": """## Workspace roles and what they allow

- Owner: everything, including billing, security, and deleting the workspace.
- Admin: manages members and integrations.
- Editor: creates and changes documents and tasks.
- Viewer: can only read.
- Guest: sees only items shared with them directly.

## Invite a member or change a role

Owners and admins open Settings > Members. Select "Invite", enter the email, and choose a role. The invitation is valid for 7 days and can be sent again. To change a role, select the role next to the member's name. The change takes effect when the member reloads Nimbus.

## Member can open a section their role should not allow

1. Open Settings > Members, select the member, and choose "View as" to see what they can access.
2. Check their groups: if a member has several roles, the highest one applies.
3. Open the section's "Share" menu and remove any direct access given to the member.
4. Ask the member to reload Nimbus and check again.

## Remove a member

Choose "Remove" next to the name under Settings > Members. Their documents stay in the workspace, and an admin can assign them to someone else.

## Contact support about permissions

Send the member's role, their groups, and the name of the section. If someone sees data from another company, report it immediately as urgent.""",
        "de": """## Rollen im Arbeitsbereich und ihre Rechte

- Inhaber: alles, einschließlich Abrechnung, Sicherheit und Löschen des Arbeitsbereichs.
- Administrator: verwaltet Mitglieder und Integrationen.
- Bearbeiter: erstellt und ändert Dokumente und Aufgaben.
- Betrachter: kann nur lesen.
- Gast: sieht nur Inhalte, die direkt mit ihm geteilt wurden.

## Mitglied einladen oder Rolle ändern

Inhaber und Administratoren öffnen Einstellungen > Mitglieder. Wählen Sie „Einladen“, geben Sie die E-Mail-Adresse ein und wählen Sie eine Rolle. Die Einladung ist 7 Tage gültig und kann erneut gesendet werden. Um eine Rolle zu ändern, wählen Sie die Rolle neben dem Namen. Die Änderung gilt, sobald das Mitglied Nimbus neu lädt.

## Mitglied kann einen Bereich öffnen, den seine Rolle sperren sollte

1. Öffnen Sie Einstellungen > Mitglieder, wählen Sie das Mitglied und dann „Anzeigen als“, um dessen Zugriff zu sehen.
2. Prüfen Sie die Gruppen: Hat ein Mitglied mehrere Rollen, gilt die höchste.
3. Öffnen Sie das Menü „Teilen“ des Bereichs und entfernen Sie direkt vergebene Zugriffe.
4. Bitten Sie das Mitglied, Nimbus neu zu laden, und prüfen Sie erneut.

## Mitglied entfernen

Wählen Sie unter Einstellungen > Mitglieder neben dem Namen „Entfernen“. Die Dokumente bleiben im Arbeitsbereich, und ein Administrator kann sie einer anderen Person zuweisen.

## Support zu Berechtigungen kontaktieren

Senden Sie die Rolle, die Gruppen und den Namen des Bereichs. Wenn jemand Daten eines anderen Unternehmens sieht, melden Sie das sofort als dringend.""",
        "fr": """## Rôles de l'espace et droits associés

- Propriétaire : tout, y compris la facturation, la sécurité et la suppression de l'espace.
- Administrateur : gère les membres et les intégrations.
- Éditeur : crée et modifie les documents et les tâches.
- Lecteur : peut seulement lire.
- Invité : voit uniquement les éléments partagés directement avec lui.

## Inviter un membre ou changer un rôle

Les propriétaires et administrateurs ouvrent Paramètres > Membres. Choisissez « Inviter », saisissez l'adresse e-mail et choisissez un rôle. L'invitation est valable 7 jours et peut être renvoyée. Pour changer un rôle, sélectionnez-le à côté du nom. Le changement prend effet quand le membre recharge Nimbus.

## Un membre ouvre une section que son rôle devrait interdire

1. Ouvrez Paramètres > Membres, sélectionnez le membre et choisissez « Voir en tant que » pour vérifier ses accès.
2. Vérifiez ses groupes : si un membre a plusieurs rôles, le plus élevé s'applique.
3. Ouvrez le menu « Partager » de la section et retirez les accès directs accordés au membre.
4. Demandez au membre de recharger Nimbus et vérifiez à nouveau.

## Retirer un membre

Choisissez « Retirer » à côté du nom dans Paramètres > Membres. Ses documents restent dans l'espace, et un administrateur peut les attribuer à une autre personne.

## Contacter l'assistance pour les autorisations

Envoyez le rôle du membre, ses groupes et le nom de la section. Si quelqu'un voit les données d'une autre entreprise, signalez-le immédiatement comme urgent.""",
        "es": """## Roles del espacio y qué permiten

- Propietario: todo, incluidos facturación, seguridad y eliminación del espacio.
- Administrador: gestiona miembros e integraciones.
- Editor: crea y modifica documentos y tareas.
- Lector: solo puede leer.
- Invitado: solo ve los elementos compartidos directamente con él.

## Invitar a un miembro o cambiar un rol

Los propietarios y administradores abren Configuración > Miembros. Elija «Invitar», introduzca el correo y seleccione un rol. La invitación es válida durante 7 días y se puede volver a enviar. Para cambiar un rol, selecciónelo junto al nombre. El cambio se aplica cuando el miembro recarga Nimbus.

## Un miembro abre una sección que su rol debería bloquear

1. Abra Configuración > Miembros, seleccione al miembro y elija «Ver como» para comprobar a qué puede acceder.
2. Revise sus grupos: si un miembro tiene varios roles, se aplica el más alto.
3. Abra el menú «Compartir» de la sección y quite los accesos directos concedidos al miembro.
4. Pida al miembro que recargue Nimbus y compruébelo de nuevo.

## Quitar a un miembro

Elija «Quitar» junto al nombre en Configuración > Miembros. Sus documentos permanecen en el espacio y un administrador puede asignarlos a otra persona.

## Contactar con soporte sobre permisos

Envíe el rol del miembro, sus grupos y el nombre de la sección. Si alguien ve datos de otra empresa, comuníquelo de inmediato como urgente.""",
    },
    "notifications": {
        "en": """## Choose which notifications you receive

Open Settings > Notifications. For each event, such as a new task or a comment, turn email, in-app, and mobile push on or off. Every member controls their own settings. To pause everything, set quiet hours.

## Get one daily summary instead of single emails

Under Settings > Notifications, set email to "Daily digest". Nimbus then sends one summary at 8:00 in your time zone.

## Task alerts arrive twice for one event

1. Check whether both email and in-app are on for that event; each channel sends its own alert.
2. If you follow both a task and its project, you receive an alert for each. Unfollow one of them.
3. If the Slack integration posts to a channel you read, turn off either Slack or email for that event.
4. Check whether you were also invited with a second email address.

## Notification emails do not arrive

1. Look in the spam folder and allow the sender no-reply@nimbus.example.
2. Check that quiet hours are off and the project is not muted.
3. Select "Send test email" under Settings > Notifications. If the test arrives, the problem is in the event settings.

## Contact support about notifications

Send the event type, the time, the channel, and the task link. For duplicates, include the time of both alerts.""",
        "de": """## Benachrichtigungen auswählen

Öffnen Sie Einstellungen > Benachrichtigungen. Schalten Sie für jedes Ereignis, etwa eine neue Aufgabe oder einen Kommentar, E-Mail, In-App und Push ein oder aus. Jedes Mitglied verwaltet seine eigenen Einstellungen. Mit Ruhezeiten pausieren Sie alle Benachrichtigungen.

## Tägliche Zusammenfassung statt einzelner E-Mails

Stellen Sie unter Einstellungen > Benachrichtigungen E-Mail auf „Tägliche Zusammenfassung“. Nimbus sendet dann eine Übersicht um 8:00 Uhr in Ihrer Zeitzone.

## Aufgabenhinweise kommen für ein Ereignis doppelt

1. Prüfen Sie, ob für das Ereignis E-Mail und In-App aktiv sind; jeder Kanal sendet einen eigenen Hinweis.
2. Wenn Sie einer Aufgabe und ihrem Projekt folgen, erhalten Sie für beide einen Hinweis. Beenden Sie eines davon.
3. Wenn die Slack-Integration in einem Kanal postet, den Sie lesen, schalten Sie für das Ereignis Slack oder E-Mail aus.
4. Prüfen Sie, ob Sie zusätzlich mit einer zweiten E-Mail-Adresse eingeladen wurden.

## Benachrichtigungs-E-Mails kommen nicht an

1. Sehen Sie im Spam-Ordner nach und geben Sie den Absender no-reply@nimbus.example frei.
2. Prüfen Sie, ob Ruhezeiten aus sind und das Projekt nicht stummgeschaltet ist.
3. Wählen Sie „Test-E-Mail senden“ unter Einstellungen > Benachrichtigungen. Kommt der Test an, liegt das Problem bei den Ereigniseinstellungen.

## Support zu Benachrichtigungen kontaktieren

Senden Sie Ereignistyp, Zeitpunkt, Kanal und den Link zur Aufgabe. Nennen Sie bei doppelten Hinweisen beide Zeitpunkte.""",
        "fr": """## Choisir les notifications reçues

Ouvrez Paramètres > Notifications. Pour chaque événement, comme une nouvelle tâche ou un commentaire, activez ou désactivez l'e-mail, l'application et les notifications mobiles. Chaque membre gère ses propres réglages. Pour tout suspendre, définissez des heures calmes.

## Recevoir un résumé quotidien au lieu d'e-mails séparés

Dans Paramètres > Notifications, réglez l'e-mail sur « Résumé quotidien ». Nimbus envoie alors un seul résumé à 8 h 00 dans votre fuseau horaire.

## Les alertes de tâche arrivent en double

1. Vérifiez si l'e-mail et l'application sont tous deux activés pour l'événement ; chaque canal envoie sa propre alerte.
2. Si vous suivez une tâche et son projet, vous recevez une alerte pour chacun. Cessez de suivre l'un des deux.
3. Si l'intégration Slack publie dans un canal que vous lisez, désactivez Slack ou l'e-mail pour cet événement.
4. Vérifiez si vous avez aussi été invité avec une seconde adresse e-mail.

## Les e-mails de notification n'arrivent pas

1. Regardez dans les courriers indésirables et autorisez l'expéditeur no-reply@nimbus.example.
2. Vérifiez que les heures calmes sont désactivées et que le projet n'est pas en sourdine.
3. Choisissez « Envoyer un e-mail de test » dans Paramètres > Notifications. Si le test arrive, le problème vient des réglages de l'événement.

## Contacter l'assistance pour les notifications

Envoyez le type d'événement, l'heure, le canal et le lien de la tâche. Pour un doublon, indiquez l'heure des deux alertes.""",
        "es": """## Elegir qué notificaciones recibe

Abra Configuración > Notificaciones. Para cada evento, como una tarea nueva o un comentario, active o desactive el correo, la aplicación y los avisos móviles. Cada miembro gestiona sus propios ajustes. Para pausarlo todo, defina horas de silencio.

## Recibir un resumen diario en lugar de correos sueltos

En Configuración > Notificaciones, ponga el correo en «Resumen diario». Nimbus enviará un único resumen a las 8:00 en su zona horaria.

## Las alertas de tareas llegan duplicadas

1. Compruebe si el correo y la aplicación están activados para ese evento; cada canal envía su propia alerta.
2. Si sigue una tarea y también su proyecto, recibe una alerta por cada uno. Deje de seguir uno de los dos.
3. Si la integración de Slack publica en un canal que usted lee, desactive Slack o el correo para ese evento.
4. Compruebe si también le invitaron con una segunda dirección de correo.

## No llegan los correos de notificación

1. Mire en la carpeta de spam y autorice al remitente no-reply@nimbus.example.
2. Compruebe que las horas de silencio están desactivadas y que el proyecto no está silenciado.
3. Elija «Enviar correo de prueba» en Configuración > Notificaciones. Si la prueba llega, el problema está en los ajustes del evento.

## Contactar con soporte sobre notificaciones

Envíe el tipo de evento, la hora, el canal y el enlace de la tarea. Si hay duplicados, indique la hora de ambas alertas.""",
    },
    "integrations": {
        "en": """## Connect a calendar or Slack

Admins open Settings > Integrations, choose Google Calendar, Outlook, or Slack, and select "Connect". Sign in to the other service and approve the requested permissions. Nimbus synchronizes every 15 minutes.

## Calendar events stopped syncing after a permission change

1. Open Settings > Integrations. A connector that has lost access shows "Needs attention".
2. Select "Reconnect" and approve calendar access again. An administrator of Google or Microsoft may have to allow Nimbus first.
3. Check that the right calendars are still selected.
4. Select "Sync now" and wait a few minutes. Reconnecting also adds events from the last 30 days that were missed.

## Slack updates do not appear in a channel

Check the channel selected under Settings > Integrations > Slack. For a private channel, first type "/invite @Nimbus" in that channel. Then select "Send test message".

## Disconnect an integration

Select "Disconnect" next to the integration. Events and messages that were already synchronized stay in Nimbus, but nothing new is added. You can connect again at any time.

## Contact support about an integration

Send the name of the integration, the status shown, the time of the last successful sync, and one example event. Never send passwords or access tokens of the other service.""",
        "de": """## Kalender oder Slack verbinden

Administratoren öffnen Einstellungen > Integrationen, wählen Google Kalender, Outlook oder Slack und dann „Verbinden“. Melden Sie sich beim anderen Dienst an und bestätigen Sie die angeforderten Berechtigungen. Nimbus synchronisiert alle 15 Minuten.

## Kalendertermine werden nach einer Berechtigungsänderung nicht mehr synchronisiert

1. Öffnen Sie Einstellungen > Integrationen. Eine Verbindung ohne Zugriff zeigt „Aktion erforderlich“.
2. Wählen Sie „Erneut verbinden“ und bestätigen Sie den Kalenderzugriff. Möglicherweise muss ein Administrator von Google oder Microsoft Nimbus zuerst freigeben.
3. Prüfen Sie, ob noch die richtigen Kalender ausgewählt sind.
4. Wählen Sie „Jetzt synchronisieren“ und warten Sie einige Minuten. Dabei werden auch verpasste Termine der letzten 30 Tage ergänzt.

## Slack-Meldungen erscheinen nicht im Kanal

Prüfen Sie den unter Einstellungen > Integrationen > Slack ausgewählten Kanal. Geben Sie in einem privaten Kanal zuerst „/invite @Nimbus“ ein. Wählen Sie danach „Testnachricht senden“.

## Integration trennen

Wählen Sie neben der Integration „Trennen“. Bereits synchronisierte Termine und Nachrichten bleiben in Nimbus, es kommt aber nichts Neues hinzu. Sie können die Verbindung jederzeit wiederherstellen.

## Support zu einer Integration kontaktieren

Senden Sie den Namen der Integration, den angezeigten Status, den Zeitpunkt der letzten erfolgreichen Synchronisierung und einen Beispieltermin. Senden Sie niemals Passwörter oder Zugriffstoken des anderen Dienstes.""",
        "fr": """## Connecter un calendrier ou Slack

Les administrateurs ouvrent Paramètres > Intégrations, choisissent Google Agenda, Outlook ou Slack, puis « Connecter ». Connectez-vous à l'autre service et acceptez les autorisations demandées. Nimbus synchronise toutes les 15 minutes.

## Les événements du calendrier ne se synchronisent plus après un changement d'autorisation

1. Ouvrez Paramètres > Intégrations. Un connecteur qui a perdu l'accès affiche « Action requise ».
2. Choisissez « Reconnecter » et acceptez de nouveau l'accès au calendrier. Un administrateur Google ou Microsoft doit parfois autoriser Nimbus d'abord.
3. Vérifiez que les bons calendriers sont toujours sélectionnés.
4. Choisissez « Synchroniser maintenant » et patientez quelques minutes. La reconnexion ajoute aussi les événements manqués des 30 derniers jours.

## Les messages Slack n'apparaissent pas dans le canal

Vérifiez le canal choisi dans Paramètres > Intégrations > Slack. Pour un canal privé, saisissez d'abord « /invite @Nimbus » dans ce canal. Choisissez ensuite « Envoyer un message de test ».

## Déconnecter une intégration

Choisissez « Déconnecter » à côté de l'intégration. Les événements et messages déjà synchronisés restent dans Nimbus, mais rien de nouveau n'est ajouté. Vous pouvez vous reconnecter à tout moment.

## Contacter l'assistance pour une intégration

Envoyez le nom de l'intégration, l'état affiché, l'heure de la dernière synchronisation réussie et un exemple d'événement. N'envoyez jamais les mots de passe ni les jetons d'accès de l'autre service.""",
        "es": """## Conectar un calendario o Slack

Los administradores abren Configuración > Integraciones, eligen Google Calendar, Outlook o Slack y seleccionan «Conectar». Inicie sesión en el otro servicio y acepte los permisos solicitados. Nimbus sincroniza cada 15 minutos.

## Los eventos del calendario dejaron de sincronizarse tras un cambio de permisos

1. Abra Configuración > Integraciones. Un conector que ha perdido el acceso muestra «Requiere atención».
2. Elija «Volver a conectar» y acepte de nuevo el acceso al calendario. Es posible que un administrador de Google o Microsoft deba autorizar antes a Nimbus.
3. Compruebe que siguen seleccionados los calendarios correctos.
4. Elija «Sincronizar ahora» y espere unos minutos. Al volver a conectar también se añaden los eventos perdidos de los últimos 30 días.

## Los avisos de Slack no aparecen en el canal

Compruebe el canal elegido en Configuración > Integraciones > Slack. Si el canal es privado, escriba primero «/invite @Nimbus» en ese canal. Después elija «Enviar mensaje de prueba».

## Desconectar una integración

Elija «Desconectar» junto a la integración. Los eventos y mensajes ya sincronizados permanecen en Nimbus, pero no se añade nada nuevo. Puede volver a conectarla en cualquier momento.

## Contactar con soporte sobre una integración

Envíe el nombre de la integración, el estado que aparece, la hora de la última sincronización correcta y un evento de ejemplo. Nunca envíe contraseñas ni tokens de acceso del otro servicio.""",
    },
}
