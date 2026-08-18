# TWITCH_SETUP

1. Twitch Developer Console öffnen.
2. Neue Application erstellen.
3. OAuth Redirect URL eintragen:

```text
https://chatpin.hoktaar.de/api/auth/twitch/callback
```

4. Client ID und Client Secret in `.env` setzen.
5. EventSub Webhook URL:

```text
https://chatpin.hoktaar.de/webhooks/twitch/eventsub
```

6. Benötigte Scopes:

```text
channel:manage:redemptions
channel:read:redemptions
```

7. Nach Login im Dashboard:
   - `Twitch Reward erstellen`
   - `EventSub verbinden`

## Wichtige Einschränkung

ChatPin kann Kanalpunkte nicht beliebig abbuchen. Zuschauer müssen eine Twitch Custom Reward einlösen. ChatPin kann nur Rewards vollständig verwalten, die von der ChatPin Twitch-App erstellt wurden.
