# RetailMind AI einrichten

Du musst nichts installieren. Alles läuft im Browser. Du legst sechs Konten an und trägst Schlüssel ein. Plane dafür etwa zwei Stunden ein und geh in dieser Reihenfolge vor. Nach jedem Schritt prüfst du in der App unter **System check**, ob der Punkt grün ist.

| Konto | Wofür | Kosten |
|---|---|---|
| GitHub | Ablage des Codes, Zeitplaner | kostenlos |
| Streamlit Community Cloud | Öffentlicher Link zur App | kostenlos |
| Anthropic Console | Sprachmodell | Guthaben aufladen, 5 USD reichen für den Prototyp |
| Supabase | Speicher für Automatisierungen und Versandprotokoll | kostenlos |
| Gmail (neues Projektkonto) | Mailversand | kostenlos |
| Telegram (BotFather) | Sofortkanal per Messenger | kostenlos |

Lege dir eine Notiz an, in der du alle Schlüssel sammelst. Schlüssel gehören nie in eine Datei auf GitHub.

## 1. Code auf GitHub ablegen

1. Konto auf github.com anlegen.
2. Oben rechts auf das Plus, **New repository**. Name `retailmind-ai`, Sichtbarkeit **Public**, anlegen. Public ist wichtig, weil der Zeitplaner dort unbegrenzt kostenlos läuft. Im Code stehen keine Schlüssel.
3. Die ZIP Datei entpacken. Auf dem Mac im Finder **Cmd + Shift + Punkt** drücken, damit die Ordner `.github` und `.streamlit` sichtbar werden.
4. Im leeren Repository auf **uploading an existing file** klicken, den gesamten Inhalt des entpackten Ordners hineinziehen (Inhalt, nicht den Ordner selbst) und unten **Commit changes**.
5. Kontrolle: Im Repository muss die Datei `.github/workflows/scheduler.yml` zu sehen sein. Fehlt sie, dann **Add file, Create new file**, als Namen genau `.github/workflows/scheduler.yml` eintippen und den Inhalt der Datei aus dem ZIP hineinkopieren.

## 2. App veröffentlichen

1. Auf share.streamlit.io mit dem GitHub Konto anmelden.
2. **Create app**, dann dein Repository wählen, Branch `main`, Main file `app.py`. Bei **App URL** einen Namen vergeben, zum Beispiel `retailmind-ai`.
3. **Deploy**. Nach ein paar Minuten läuft die App. Die Wissensbasis ist schon sichtbar, alles andere ist unter System check noch rot.
4. In der App unten rechts **Manage app**, dann die drei Punkte, **Settings, Secrets**. Dort den Inhalt von `secrets_template.toml` einfügen. Trage zuerst nur `APP_ACCESS_CODE` (frei wählbar) und `APP_URL` (dein Link) ein. Die anderen Zeilen füllst du in den nächsten Schritten. Zeilen mit Platzhaltern kannst du solange löschen.

## 3. Sprachmodell

1. Auf console.anthropic.com Konto anlegen, unter **Billing** 5 USD Guthaben laden.
2. Unter **API Keys** einen Schlüssel erzeugen und sofort kopieren.
3. In den Streamlit Secrets `ANTHROPIC_API_KEY` eintragen, speichern.
4. In der App: System check, **Test language model**. Erwartet wird "Model answered: READY".
5. Kommt eine Meldung, dass das Modell nicht gefunden wurde, trag bei `ANTHROPIC_MODEL` einen Modellnamen aus der Modellübersicht der Console ein.

Ab jetzt funktioniert **Ask the research**.

## 4. Speicher

1. Auf supabase.com Konto anlegen, **New project**, Region Frankfurt, Datenbankpasswort notieren.
2. Links **SQL Editor**, **New query**, den Inhalt von `supabase_setup.sql` einfügen, **Run**.
3. In den Projekteinstellungen unter **API** die **Project URL** kopieren und den geheimen Schlüssel (heißt je nach Oberfläche **secret key** oder **service_role**). Nicht den öffentlichen Schlüssel nehmen.
4. In die Streamlit Secrets als `SUPABASE_URL` und `SUPABASE_KEY` eintragen.
5. System check, **Test storage**. Erwartet: "Supabase reachable, both tables found."

## 5. Mail

1. Ein neues Gmail Konto für das Projekt anlegen. Nimm nicht dein privates Postfach.
2. Im Google Konto unter Sicherheit die **Bestätigung in zwei Schritten** einschalten.
3. Auf myaccount.google.com/apppasswords ein **App Passwort** erzeugen (16 Zeichen).
4. In die Secrets: `SMTP_USER` ist die Gmail Adresse, `SMTP_PASSWORD` das App Passwort. `SMTP_HOST` und `SMTP_PORT` bleiben wie in der Vorlage.
5. In der App links dein Profil speichern, dann System check, **Send test email**.

## 6. Telegram

1. Telegram öffnen (App oder web.telegram.org) und nach **@BotFather** suchen. Das ist der offizielle Bot von Telegram, erkennbar am blauen Haken.
2. `/newbot` schicken. Als Namen `RetailMind AI` eingeben, als Benutzernamen etwas Eindeutiges, das auf `bot` endet, zum Beispiel `retailmind_cbs_bot`.
3. BotFather antwortet mit einem **Token** (Zahlen, Doppelpunkt, Buchstaben). Das ist der Schlüssel des Bots.
4. In die Streamlit Secrets `TELEGRAM_BOT_TOKEN` eintragen und speichern.
5. In der App links das Profil speichern, dann **Open RetailMind in Telegram** klicken, in Telegram **Start** drücken und zurück in der App **Check connection** klicken.
6. System check, **Send test Telegram**.

Jede Person, die Telegram Briefings bekommen soll, verbindet sich einmal auf diesem Weg.

## 7. Zeitplaner

Der Zeitplaner läuft bei GitHub und braucht die Schlüssel ein zweites Mal.

1. Im Repository **Settings, Secrets and variables, Actions**.
2. Unter **Secrets** jeweils mit **New repository secret** anlegen, Namen exakt so: `ANTHROPIC_API_KEY`, `SUPABASE_URL`, `SUPABASE_KEY`, `SMTP_USER`, `SMTP_PASSWORD`, `TELEGRAM_BOT_TOKEN`.
3. Unter **Variables** anlegen: `APP_URL`. Falls du in Schritt 3 das Modell geändert hast, auch `ANTHROPIC_MODEL`.
4. Oben im Repository auf **Actions**, Workflows erlauben, links **RetailMind scheduler**, **Run workflow**.
5. Den Lauf anklicken. Im Schritt `python scheduler.py` muss stehen: `Storage: supabase | due automations: 0`.

## 8. Gesamttest

1. In der App unter Automations die drei Vorlagen aus **Quick start** hinzufügen.
2. Bei jeder **Send now** drücken. Mail und Telegram müssen ankommen, der Eintrag erscheint im Delivery log.
3. Für den Test des Zeitplaners eine Automatisierung **Daily** auf die nächste volle Stunde legen und abwarten. Die Zustellung kommt bis etwa 30 Minuten nach der gewählten Zeit.



## 8. Zuverlässige Zeitsteuerung mit cron-job.org

GitHub startet geplante Abläufe bei kostenlosen Konten nur unregelmäßig, beobachtet wurden 7 bis 10 Stunden Abstand. cron-job.org startet sie stattdessen minutengenau.

**GitHub-Schlüssel (nur für dieses Repository, darf nur Abläufe starten)**
1. github.com → Profilbild → **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
2. Name `cron-job-retailmind`, Ablaufdatum 31.01.2027, **Only select repositories** → `retailmind-ai`.
3. Unter **Repository permissions** → **Actions** → **Read and write**. Erstellen und den Schlüssel kopieren.

**Zwei Aufträge bei cron-job.org (kostenloses Konto)**

| Feld | Auftrag 1: Zeitplaner | Auftrag 2: App wach halten |
|---|---|---|
| URL | `https://api.github.com/repos/kiara-111/retailmind-ai/actions/workflows/scheduler.yml/dispatches` | `https://api.github.com/repos/kiara-111/retailmind-ai/actions/workflows/keep-awake.yml/dispatches` |
| Zeitplan | alle 10 Minuten | alle 4 Stunden |
| Request method (Advanced) | POST | POST |
| Request body | `{"ref":"main"}` | `{"ref":"main"}` |
| Headers | `Accept: application/vnd.github+json`, `Authorization: Bearer <Schlüssel>`, `X-GitHub-Api-Version: 2022-11-28` | gleich |

Mit **Test run** prüfen: Erwartet wird Status **204**. Danach erscheint in GitHub unter Actions ein neuer Lauf.

## Analytics freischalten (einmalig)

1. In Supabase links **SQL Editor**, dann **New query**.
2. Den Inhalt von `supabase_analytics.sql` einfügen und **Run** klicken.
3. In der App unter System check **Test storage** klicken. Erwartet: "Supabase reachable, all three tables found."

Ab dann wird jede Antwort und jeder Bericht gespeichert und kann bewertet werden. Die Seite **Analytics** zeigt Bewertungen, Nutzung, Wissenslücken, die automatische Prüfung und den Export.

## Kanäle Teams und WhatsApp freischalten (einmalig)

1. In Supabase links **SQL Editor**, dann **New query**.
2. Den Inhalt von `supabase_channels.sql` einfügen und **Run** klicken.
3. In der App unter System check **Test storage** klicken. Erwartet: "Supabase reachable, all three tables found."

### Microsoft Teams

Keine Schlüssel nötig. Jede Person verbindet in der Seitenleiste unter **Microsoft Teams** ihren eigenen Kanal. Die Schritte stehen im Fenster **Connect Teams**: in Teams beim Kanal über die drei Punkte **Workflows** öffnen, die Vorlage **Webhook-Warnungen an einen Kanal senden** wählen, die angezeigte Adresse kopieren und in der App einfügen. Private Kanäle gehen nicht.

### WhatsApp (Meta Cloud API)

1. Auf developers.facebook.com eine App anlegen, Anwendungsfall **WhatsApp**. Meta legt eine kostenlose Testnummer an.
2. Unter **WhatsApp, API Setup** die **Phone number ID** notieren und bis zu fünf Empfängernummern hinzufügen und bestätigen.
3. Im WhatsApp Manager eine Vorlage anlegen: Kategorie **Utility**, Name `retailmind_briefing`, Sprache **English**.
   * Text: `Your new RetailMind briefing on {{1}} is ready. Key message: {{2}}`
   * Button **Visit website**, Text `Read the full briefing`, URL dynamisch: `https://retailmind-ai1.streamlit.app/?b={{1}}`
   * Einreichen und auf die Freigabe warten.
4. In den Business-Einstellungen einen **Systemnutzer** anlegen, ihm App und WhatsApp-Konto zuweisen und einen Token ohne Ablaufdatum mit den Rechten `whatsapp_business_messaging` und `whatsapp_business_management` erzeugen.
5. In Streamlit Secrets und in GitHub Secrets eintragen: `WHATSAPP_TOKEN` und `WHATSAPP_PHONE_NUMBER_ID`.
6. In der App in der Seitenleiste **Connect WhatsApp**, Nummer eingeben, Testnachricht abwarten.

### Teilen und Meeting-One-Pager

Jedes Briefing hat in der App, in der Mail und auf der Briefing-Seite die Knöpfe **Share in Teams** und **Forward to my team**. Das Format **Meeting one-pager (PDF)** schickt eine druckfertige Seite als Anhang (Mail) oder Dokument (Telegram). Jeder andere Bericht lässt sich in der App ebenfalls als One-Pager herunterladen.

## Quellen in der App ergänzen (einmalig freischalten)

1. In Supabase **SQL Editor**, **New query**, den Inhalt von `supabase_sources.sql` einfügen und **Run** klicken.
2. In der App unter **Knowledge base** den Schalter **Add a source** einschalten. Drei Wege:
   * **Upload PDF:** PDF hineinziehen, **Read the PDF** klicken. Die App findet die DOI, holt die Referenz von Crossref und lässt Claude die Zusammenfassung aus dem Volltext entwerfen. Die PDF wird nicht gespeichert.
   * **Find by DOI or title:** DOI oder Titel eingeben, Treffer mit **Use** übernehmen.
   * **Enter manually:** alles selbst eintragen, die APA-7-Referenz entsteht beim Tippen.
3. Alles prüfen und **Save to knowledge base** klicken. Die Quelle bekommt die nächste freie Nummer (R40, R41 ...), ist als "team check open" markiert und wird ab sofort in Antworten und Briefings genutzt.

## Wissensbasis pflegen

Die Datei `knowledge_base.xlsx` ist euer Datenfundament. Auf dem Blatt "How to fill in" stehen die Regeln. Nach dem Bearbeiten die Datei im Repository über **Add file, Upload files** ersetzen. Die App lädt sich danach selbst neu.

Die 14 Starteinträge habe ich aus dem Gedächtnis angelegt, damit die App testbar ist. Sie sind in der App als "not yet verified" markiert. Jeder Eintrag samt DOI muss von euch am Original geprüft werden, bevor er in den Pitch geht.

## Grenzen, die ihr kennen und im Pitch offen benennen solltet

* **Kein eigenes Sprachmodell.** Ein bestehendes Modell antwortet ausschließlich auf Basis eurer geprüften Artikel und nennt die Quelle.
* **Fester Datensatz.** Die Automatisierungen gehen die Artikel der Reihe nach durch. Nach einem Durchlauf beginnen sie von vorn. Neue Inhalte gibt es nur, wenn ihr Artikel ergänzt.
* **WhatsApp nur als Kurzfassung.** WhatsApp erlaubt geschäftliche Nachrichten nur über von Meta genehmigte Vorlagen. RetailMind schickt deshalb Thema und Kernaussage mit einem Link zum vollständigen Briefing. Die Testnummer erreicht höchstens fünf freigegebene Empfänger. Den vollständigen Text liefern Mail, Telegram und Teams. Ist ein Kanal nicht verbunden, kommt der Bericht per Mail.
* **LinkedIn wird nicht automatisch veröffentlicht.** Der Entwurf kommt zum gewählten Zeitpunkt, veröffentlicht wird mit einem Klick durch die Person selbst.
* **Zeitplaner mit Verzögerung.** GitHub startet zweimal pro Stunde und manchmal einige Minuten später.
* **Anmeldung per Mail-Code.** Wer sich anmeldet, bekommt einen sechsstelligen Code an die eingegebene Adresse und bleibt danach 30 Tage auf dem Gerät angemeldet. Der Teamcode (APP_ACCESS_CODE) funktioniert weiter als Ausweichweg, zum Beispiel für die Jury, und überspringt die Mailprüfung. Wer den Teamcode kennt, kann sich daher mit jeder Adresse anmelden: für einen Prototyp vertretbar, im echten Einsatz würde man das per Firmenkonto (Microsoft Login) lösen.
* **Kein Nachtraining des Modells.** RetailMind lernt aus Bewertungen über Beispiele und Stilregeln im Prompt. Der Export liefert die Daten, mit denen man ein Modell später feintunen oder systematisch testen könnte.
* Die kostenlose App schläft nach längerer Inaktivität ein. Vor der Demo einmal öffnen.
