# Implementierung für Coding-Agenten

1. `tokens/chatpin-tokens.css` global importieren oder die Werte aus `chatpin-tokens.json` in das bestehende Theme übernehmen.
2. Für ein dunkles Dashboard `assets/logo/chatpin-logo-dark.svg` verwenden. Alt-Text: `ChatPin`.
3. `chatpin-mark.svg` für Favicon, kompakte Navigation und PWA-Maske verwenden; Rastervarianten aus `assets/app-icons` nur dort einsetzen, wo PNG verlangt wird.
4. Inter über einen selbst gehosteten Font oder eine datenschutzkonforme Quelle einbinden; mindestens 400, 500, 600, 700 und 800.
5. UI-Komponenten ausschließlich mit Tokens bauen. Keine frei erfundenen Violett-, Gelb- oder Grautöne.
6. Buttons: mindestens 44 px Touchhöhe. Fokus sichtbar. Icons nie ohne zugänglichen Namen.
7. Notizstatus zusätzlich zu Farbe mit Text und Icon kennzeichnen.
8. OBS-Overlay verwendet transparenten Hintergrund, Snow als Textfarbe und Raised Slate mit 92 % Deckkraft für Karten.
9. Vor Release Screenshots für 375 px, 768 px, 1440 px und OBS 1920×1080 prüfen.

## Empfohlene Dateizuordnung

- `/public/brand/chatpin-logo-dark.svg`
- `/public/brand/chatpin-logo-light.svg`
- `/public/brand/chatpin-mark.svg`
- `/src/styles/chatpin-tokens.css`
- `/src/theme/chatpin-tokens.json`

## Beispiel

```tsx
export function BrandLogo() {
  return <img src="/brand/chatpin-logo-dark.svg" alt="ChatPin" width={240} height={70} />;
}
```
