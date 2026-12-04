# A.I.M.S demo video script (≤ 4 min)

Team **2 + 1** · DS2 Hackathon · 4 Dec 2026
**Kyle narrates. Luther drives the app on screen** (`streamlit run app.py`, sidebar open).

**Target length: 3:30.** That leaves 30 seconds spare for slow answers. About 450 spoken words.

## Before you hit record

- [ ] App running, **Clear chat** pressed, language set to **Auto**.
- [ ] Sidebar shows **9/9 datasets configured** (all green). If not, stop and tell Luther.
- [ ] Run every question below once before recording, so the Connector cache is warm and answers come fast.
- [ ] Close `.env`, terminals and anything else that shows a token or key. **No secrets on screen.**
- [ ] Browser zoom about 110% so the text is readable in the video.
- [ ] If an answer takes more than 10 seconds, keep talking (lines marked *filler*) or cut the wait out when editing.

---

## 0:00–0:25 · The problem

**Screen:** the app home page, title "A.I.M.S — Make the Pilot Data Make Sense".

> Hallo, Geiá sou, Pozdravljeni! Hi, we're team 2 + 1, and this is A.I.M.S.

*Say it: Hallo = HAH-loh (German), Geiá sou = YAH-soo (Greek), Pozdravljeni = poz-drahv-LYEH-nee (Slovenian).*
> Cities like Murska Sobota publish great open data: air quality sensors, traffic counters, bike-hire stations. But to use it, a citizen would have to read raw JSON from nine different APIs.
> A.I.M.S lets anyone ask a plain question and get a plain answer, with every number coming live from the DS2 Connector.

## 0:25–0:55 · The DS2 Connector, and disclosure

**Screen:** Luther points the mouse at the sidebar list **DS2 Connector Datasets** (9 green dots).

> Here are the nine datasets we acquired in the DS2 Portal: seven from the Murska Sobota pilot (air quality, traffic, bike stations, geo, streets, districts and settlements) and two from the Cluj-Napoca pilot.
> Each one is fetched through the Connector's data plane with its own access token. We don't use any other data source, and if the Connector has no data, the agent says so.
> One disclosure: before kick-off we prepared only the project skeleton: empty file stubs, Docker and Helm placeholders, and our team notes. All the agent logic you'll see was written during the event.

## 0:55–1:35 · Question 1: air quality

**Screen:** click the sidebar button
*"How is the air quality in Murska Sobota right now? Are any pollutants above WHO or EU limits?"*

> Let's start with the basics: how's the air in Murska Sobota today?
> *(filler)* The agent picks the right tool, pulls today's sensor readings through the Connector, and checks them against WHO and EU health limits.

**When the answer appears:** point at one pollutant value and its limit, then at the grey line under the answer.

> It gives the readings in plain words and tells us which pollutants are near or over the limits. And this line underneath shows exactly which DS2 tool was called. No made-up numbers.

## 1:35–2:10 · Question 2: data quality

**Screen:** click *"Can I trust the Murska Sobota air quality dataset? Check for missing values, stuck sensors, or odd readings."*

> But can we trust that data? A.I.M.S also audits the dataset itself.

**When the answer appears:**

> It flags missing values (for example, some fine-dust readings are often empty), stuck sensors, odd spikes and how fresh the data is. That's useful for citizens, and for the city's data team too.

## 2:10–2:45 · Question 3: clean commute

**Screen:** click *"Should I bike or drive in Murska Sobota, and what hour usually has the least traffic?"*

> Now something practical: should I bike or drive to work?
> *(filler)* Here it combines two datasets, air quality and the traffic counters, plus the bike-hire stations.

**When the answer appears:**

> It recommends biking or driving and the quietest hour to travel, based on traffic counter history. Three datasets, one answer.

## 2:45–3:15 · Cross-pilot bonus: Slovenia vs Romania

**Screen:** click *"Compare air quality and bike-sharing stations between Murska Sobota (Slovenia) and Cluj-Napoca (Romania)."*

> A.I.M.S isn't limited to one city. It also connects to the Cluj-Napoca pilot in Romania.

**When the answer appears:**

> Side by side: air quality in both cities, and live free bikes at Cluj's ClujBike stations. Two pilots, two countries, same Connector.

## 3:15–3:35 · Cross-pilot bonus: languages

**Screen:** set **Response language** to **Slovenian (Slovenščina)**, type *"How is the air quality in Murska Sobota right now?"* and press Enter.
*(If there's time, switch to Romanian or Greek and ask again. Skip it if the clock is past 3:30.)*

> And for the people who actually live there, it answers in their language: Slovenian, Romanian, or Greek.

## 3:35–3:50 · Close

**Screen:** back to the full chat page.

> A.I.M.S: live DS2 pilot data, turned into answers anyone can use. It's packaged as a Docker image and Helm chart for the DS2 Marketplace. Thanks for watching!

---

## Backup plan

- **An answer fails or is wrong on the take:** press **Clear chat**, re-ask, and cut the bad part out when editing.
- **Gemini is slow or rate-limited:** the app falls back to a second model by itself. Just wait, and cut the wait when editing.
- **Running long:** drop the language section first, then Question 2. Keep at least 3 questions.
- **Swap a question:** *"Where are the bike-hire stations in Cluj-Napoca with free bikes right now?"* is a safe replacement (also in the sidebar).

## Checklist against the judging rules

- [x] Under 4 minutes (target 3:30–3:50)
- [x] Problem stated (0:00)
- [x] DS2 Connector APIs shown (0:25, plus the tool line under every answer)
- [x] At least 3 questions (4, plus the language demo)
- [x] Cross-pilot bonus: Slovenia vs Romania comparison **and** an answer in Slovenian
- [x] Pre-event code disclosed (0:45)
- [x] No keys or tokens on screen
