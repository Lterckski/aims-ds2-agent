# A.I.M.S (Air In My Street) demo video script (≤ 4 min)

Team **2 + 1** · DS2 Hackathon · 4 Dec 2026
**Kyle narrates. Luther drives the app on screen** (`streamlit run app.py`, sidebar open).

**Target length: 3:30.** That leaves 30 seconds spare for slow answers. About 450 spoken words.

## Before you hit record

- [ ] App running, **New conversation** pressed, language set to **Auto**.
- [ ] Sidebar shows **🟢 DS2 Connector (9 of 9 live)** (expand it to verify all 9 green dots). If not, stop and tell Luther.
- [ ] Run every question below once before recording, so the Connector cache is warm and answers come fast.
- [ ] Close `.env`, terminals and anything else that shows a token or key. **No secrets on screen.**
- [ ] Browser zoom about 110% so the text is readable in the video.
- [ ] If an answer takes more than 10 seconds, keep talking (lines marked *filler*) or cut the wait out when editing.

---

## 0:00–0:25 · The problem

**Screen:** the app home page, A.I.M.S logo and title "A.I.M.S · Air In My Street", with four starter cards under "What would you like to know about your neighborhood?"

> Buna ziua, Geiá sou, Pozdravljeni! Greetings, we're team 2 + 1, and this is A.I.M.S: Air In My Street.

*Say it: Buna ziua = BOO-nuh ZEE-wah (Romanian), Geiá sou = YAH-soo (Greek), Pozdravljeni = poz-drahv-LYEH-nee (Slovenian).*

> Cities like Murska Sobota publish great open data: air quality sensors, traffic counters, bike-hire stations. But to use it, a citizen would have to read raw JSON from nine different APIs.
> A.I.M.S lets anyone ask a plain question and get a plain answer, with every number coming live from the DS2 Connector.

## 0:25–0:55 · The DS2 Connector, and disclosure

**Screen:** Luther expands **🟢 DS2 Connector (9 of 9 live)** in the sidebar (showing all 9 green dots).

> Here are the nine datasets we acquired in the DS2 Portal: seven from the Murska Sobota pilot (air quality, traffic, bike stations, geo, streets, districts and settlements) and two from the Cluj-Napoca pilot.
> Each one is fetched through the Connector's data plane with its own access token. We don't use any other data source, and if the Connector has no data, the agent says so.
> One disclosure: before kick-off we prepared only the project skeleton: empty file stubs, Docker and Helm placeholders, and our team notes. All the agent logic you'll see was written during the event.

## 0:55–1:35 · Question 1: air quality

**Screen:** click the starter card **Check Live Air Quality**
*"How is the air in Murska Sobota right now? Is it safe to go outside?"*

> Let's start with the basics: how's the air in Murska Sobota today?
> *(filler)* The agent picks the right tool, pulls today's sensor readings through the Connector, and checks them against WHO and EU health limits.

**When the answer appears:** point at one pollutant value and its limit, then at the row of tool badges under the answer.

> It gives the readings in plain words and tells us which pollutants are near or over the limits. And these badges underneath show exactly which DS2 tool was called. No made-up numbers.

## 1:35–2:10 · Question 2: data quality

**Screen:** click in the sidebar under **Quick Prompts**: *"Can I trust the Murska Sobota air quality data? Check for missing or odd readings."*

> But can we trust that data? A.I.M.S also audits the dataset itself.

**When the answer appears:**

> It flags missing values (for example, some fine-dust readings are often empty), stuck sensors, odd spikes and how fresh the data is. That's useful for citizens, and for the city's data team too.

## 2:10–2:45 · Question 3: clean commute

**Screen:** click *"Should I bike or drive in Murska Sobota, and what hour has the lightest traffic?"*

> Now something practical: should I bike or drive to work?
> *(filler)* Here it combines two datasets, air quality and the traffic counters, plus the bike-hire stations.

**When the answer appears:**

> It recommends biking or driving and the quietest hour to travel, based on traffic counter history. Three datasets, one answer.

## 2:45–3:05 · Live Air Hazard Map & Traffic Roads

**Screen:** click the **Live Air Hazard Map** tab. Hover over any shaded district and toggle **Traffic Roads Only** briefly, then switch to **Cluj Napoca (Romania)** and click one ClujBike station to show the right-side **Bike Station Details** panel.

> Citizens don't just get text. A.I.M.S also plots live DS2 sensor readings as an interactive air hazard map with district shading, Google Maps style traffic roads from real Murska Sobota streets, a Know Your Air advisory panel, and clickable live ClujBike stations , plus an Ask A.I.M.S chat panel that opens right beside the map.

## 3:05–3:25 · Cross-pilot bonus: Slovenia vs Romania

**Screen:** go back to the **Ask Air In My Street** tab and click in **Quick Prompts**: *"Compare air quality and bike sharing between Murska Sobota and Cluj Napoca."*

> A.I.M.S isn't limited to one city. It normalizes Slovenian and Romanian schemas side by side: air quality in both cities, and live free bikes across 40 ClujBike stations. Two pilots, two countries, same Connector.

## 3:25–3:40 · Cross-pilot bonus: instant languages

**Screen:** switch **Response language** in the sidebar to **Slovenian (Slovenščina)** — the whole page and the conversation so far translate live. *(Optionally flip to **Romanian** or **Greek** too if under 3:35.)*

> And for the people who actually live there, switching the language selector translates the whole page and the conversation on the fly into Slovenian, Romanian, or Greek.

## 3:40–3:55 · Close

**Screen:** back to the full chat page.

> A.I.M.S: live DS2 pilot data, turned into answers anyone can use. It's packaged as a Docker image and Helm chart for the DS2 Marketplace. Thanks for watching!

---

## Backup plan

- **An answer fails or is wrong on the take:** press **New conversation**, re-ask, and cut the bad part out when editing.
- **Gemini is slow or rate-limited:** the app falls back to a second model by itself. Just wait, and cut the wait when editing.
- **Running long:** drop the language section first, then Question 2. Keep at least 3 questions.
- **Swap a question:** *"Where can I find free ClujBike bicycles right now?"* is a safe replacement (also under **Quick Prompts**).

## Checklist against the judging rules

- [x] Under 4 minutes (target 3:30–3:50)
- [x] Problem stated (0:00)
- [x] DS2 Connector APIs shown (0:25, plus the tool line under every answer)
- [x] At least 3 questions (4, plus the language demo)
- [x] Cross-pilot bonus: Slovenia vs Romania comparison **and** an answer in Slovenian
- [x] Pre-event code disclosed (0:45)
- [x] No keys or tokens on screen
