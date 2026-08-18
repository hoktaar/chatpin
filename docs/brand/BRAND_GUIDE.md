# ChatPin Corporate Identity

## Markenidee

ChatPin macht hilfreiche Beiträge aus einem schnelllebigen Stream dauerhaft sichtbar. Chatblase, Notizzettel und Pin stehen für Unterhaltung, Wissen und Verbindlichkeit.

## Markenpersönlichkeit

- hilfreich statt belehrend
- direkt statt bürokratisch
- gemeinschaftlich statt exklusiv
- spielerisch, aber nicht kindlich
- moderiert und vertrauenswürdig

## Logo

Das horizontale Logo ist die Standardform. Auf dunklen Flächen wird `chatpin-logo-dark.svg`, auf hellen Flächen `chatpin-logo-light.svg` verwendet. Das Signet `chatpin-mark.svg` ist für Favicons, Avatare und enge UI-Flächen vorgesehen.

Schutzraum: Mindestens die halbe Höhe der Chatblase rund um das Logo freihalten. Mindestbreite der Wortmarke: 160 px digital. Unterhalb davon nur das Signet verwenden.

Nicht erlaubt: stauchen, drehen, Effekte hinzufügen, Farben austauschen, auf unruhige Hintergründe setzen oder das Symbol als Twitch-Logo darstellen.

## Farben

| Rolle | Farbe | Hex |
|---|---|---|
| Primär | ChatPin Violet | `#7C3AED` |
| Primär hell | Electric Violet | `#A855F7` |
| Akzent | Pin Yellow | `#FBBF24` |
| Hintergrund | Night | `#0B0D14` |
| Oberfläche | Slate | `#131722` |
| Erhöhte Fläche | Raised Slate | `#1B2030` |
| Haupttext | Snow | `#F8FAFC` |
| Sekundärtext | Mist | `#A8B0C2` |
| Erfolg | Green | `#22C55E` |
| Warnung | Amber | `#F59E0B` |
| Fehler | Red | `#EF4444` |

Violett kennzeichnet Marke und Hauptaktionen. Gelb ist ein sparsamer Hinweisakzent und darf nicht großflächig mit weißer Schrift verwendet werden.

## Typografie

Primärschrift: **Inter** (400, 500, 600, 700, 800). Fallback: System UI. Für IDs, Zeitstempel und technische Werte: **JetBrains Mono**.

Empfohlene Hierarchie: Display 40/48, H1 32/40, H2 24/32, H3 20/28, Body 16/24, Small 14/20, Caption 12/16. Fließtext höchstens 75 Zeichen breit.

## UI-Prinzipien

- Dark Mode ist Standard, Light Mode optional.
- Karten verwenden 16 px Radius und eine feine Kontur statt starker Schatten.
- Primärbuttons sind violett, destruktive Aktionen rot und Rückerstattungen eindeutig beschriftet.
- Gelb markiert neue oder angepinnte Notizen.
- Status nie nur über Farbe kommunizieren; immer Text oder Icon ergänzen.
- Fokusrahmen, Tastaturbedienung und Kontrast nach WCAG AA einhalten.

## Notizkarten

Eine Notizkarte zeigt Kategorie, Autor, Zeitpunkt, Text, Kanalpunktekosten und Status. Originaltext und moderierte Fassung müssen visuell unterscheidbar sein. Aktionen stehen unten rechts. Auf Mobilgeräten werden Sekundäraktionen in ein Menü verschoben.

Statusfarben: wartend = Gelb, angenommen = Violett, angepinnt = Violett plus Pin, erledigt = Grün, abgelehnt = Rot, archiviert = Grau.

## Sprache

Kurze aktive Sätze: „Notiz annehmen“, „Punkte zurückerstatten“, „Für nächsten Stream vormerken“. Keine technischen Twitch-API-Begriffe in der normalen Oberfläche. Bestätigungen erklären die Konsequenz.

## Bewegung

Interaktionen dauern 120–200 ms. Neue Notizen dürfen sanft einblenden; keine dauerhaften Puls- oder Wackeleffekte. `prefers-reduced-motion` respektieren.
