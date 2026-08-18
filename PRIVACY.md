# PRIVACY

Vorlage für Datenschutzhinweise für Betrieb in DE/EU.

## Gespeicherte Daten

- Twitch User-ID und Anzeigename des Streamers.
- Twitch User-ID und Anzeigename von Zuschauern, die ChatPin-Reward einlösen.
- Eingereichte Notiztexte und Moderationsstatus.
- Audit-Logs zu Moderationsaktionen.

## Zweck

Betrieb einer interaktiven Stream-Pinnwand und Moderation von Kanalpunkte-Einlösungen.

## Aufbewahrung

Standard: 180 Tage, kanalweise konfigurierbar.

## Betroffenenrechte

MVP enthält Datenmodell für Export, Kanallöschung und Zuschauer-Anonymisierung. Produktiv sollte ein Admin-Workflow ergänzt werden, der diese Funktionen in der UI auslöst.

## Cookies/Sessions

Dashboard nutzt sichere Session-Cookies. Öffentliche Pinnwand benötigt keine Anmeldung. OBS Overlay nutzt einen widerrufbaren Token in der URL.
