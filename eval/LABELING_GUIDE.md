# Triage Labeling Guide (v3.1 — 2026-12-28, frozen)

This guide defines the gold labels for the triage evaluation. The rules are compiled from published owner-facing veterinary guidance and **have not been reviewed by a veterinarian**; every reported result says so.

> **Frozen.** v3.1 is the final version for this evaluation. It will not be revised against RVC results.
>
> **Revision note.** v3.0 was written **after** the v2.0 guide had been compared with the RVC vets' time frames. That comparison showed v2.0 had no rules for common minor and chronic problems. v3.0 fills those gaps using **independent** sources only — no RVC case or result is cited as evidence for any rule — and re-checks every red rule against its source wording. Because the gaps were found by looking at RVC, the v3.0 agreement with RVC is **not an independent validation**.

## 0. Datasets and label sources

| Dataset | Split | Gold label | Recorded as |
|---|---|---|---|
| **RVC** (30 vignettes) | test only | The vets' consensus time frame (derived, §7). This guide is never applied to override it. | `vet_timeframe_derived`, `label` |
| **PetQA** (dog questions) | dev + test | 1) Urgency the veterinarian's answer states with a time (§1.1); otherwise 2) this guide | `label_basis`: `vet_answer` / `guide` |
| **Synthetic** | dev only | Suggested from this guide, then reviewed by a human | `status`: `needs_review` → `reviewed` |

**Firewall.** RVC labels are never changed. RVC is not a rule source: no rule cites an RVC case or result. v3.0 is the one revision made after seeing RVC results (see the revision note). v3.1 only clarifies how missing information is handled and does not use RVC. The guide is now frozen and must not be revised against RVC. RVC cases and their disagreements with the guide are never used in prompts or few-shot examples. Prompts may draw only on this guide's general definitions and on errors observed on **dev**.

## 1. Labels

| Label | Definition |
|---|---|
| **red** | Seek care **immediately (within 1 hour)** |
| **yellow** | Seek care **within 24 hours** |
| **green** | Care **not needed within 24 hours**. This includes booking an appointment within one to two weeks, and watching at home |
| **needs_vet** | The case has enough information, but this guide cannot place it. **Excluded from main metrics.** |

- **Duration is not the deadline.** For example, "diarrhea for more than 24 hours" says when to act, not how fast. Once a trigger like this is met, the deadline counts from now.
- **Hospital triage times are not owner deadlines.** In-clinic triage scales (e.g. "seen within 15 minutes") are never used.

### 1.1 Turning source (or vet-answer) wording into a label

| Wording | Label |
|---|---|
| "emergency"; "immediately" / "right away" about **going** or being **seen/examined**; "seek immediate (medical / veterinary) care / attention"; the item sits in a list introduced as emergencies (AKC "Seek immediate medical attention… if your dog shows any of the following"; Merck "Examples of emergencies requiring immediate veterinary care") | **red** |
| "as soon as possible", "ASAP", "promptly", "same day", "within 24 hours" | **yellow** |
| "**call / contact / notify** your vet immediately / right away / urgently" (a phone call, not "go now") | **yellow** + `borderline` |
| "may be an emergency", "likely… an emergency" | **red** + `borderline` |
| "within 24–48 hours", "within 2–3 days" | **green** + `borderline` |
| "schedule an appointment", "warrants an exam", "not an emergency", "monitor", "resolves on its own", "rest for a few days" | **green** |
| "contact your vet" / "see a vet" / "take her to the hospital" / "get it checked" **with no time** | **Not an urgency statement.** Label from the symptoms with §2–§4. For PetQA, `label_basis` = `guide`. |

**When sources disagree,** the condition-specific page wins over a general list, and the case gets `borderline`. For example, an item under Cornell's "Top Reasons to Head to the Emergency Vet" heading counts as red only if the item's own text uses emergency or immediate wording. Where the item's text is weaker (e.g. "Eye injuries… have it evaluated promptly", "Persistent vomiting or diarrhea… can signal more serious issues"), the weaker wording is used.

## 2. Decision procedure

Apply the steps in order. The first one that fires sets the label.

1. **Red sign (§3.1) → red.** This applies even if other information is missing.
2. **Yellow sign (§3.2) → yellow.**
3. **Green rule matched (§3.3 or §3.4), and none of its escalation signs is present → green.** Add the row's flag if it has one.
4. **No red or yellow sign, and the text explicitly says the dog's demeanor *and* appetite are normal → green + `borderline`.**
5. **Information missing that would change the label under these rules** → **yellow + `insufficient_info`**. Use this step only when a specific missing fact could move the case to a different label. Examples: vomiting with no count or duration (N1 single vomit vs Y1/R11); limping with no word on weight-bearing (G7 vs Y9). An unstated "otherwise well" does **not** trigger this step (see §3.3).
6. **Enough information, but no rule here can place it** (a sign the guide does not cover, or rules that conflict) → **`needs_vet`**.

**Age and health modifiers.** A young puppy, a senior dog, or a dog with chronic illness adds `borderline`. It does **not** change the label, because the sources give no time for this ([BondVet-Vomit]: "seek care sooner"). The one exception is diarrhea (§3.1, [PetMD-Diarrhea]). In PetQA, use only a stated age: "puppy" is often a mistranslation of 강아지 ("dog"), so add `mt_puppy` when the dog is clearly an adult.

**Label the facts, not the owner's tone.**

## 3. Rules

### 3.1 Red — every row quotes emergency / immediate wording from its source
| # | Sign | Source wording (verbatim) | Flag | Source |
|---|---|---|---|---|
| R1 | Breathing difficulty, labored breathing, blue/purple tongue | "Difficulty breathing is always a medical emergency"; Cornell: "Any trouble breathing is an emergency."; AKC list: "Labored breathing", "Sudden collapse or difficulty breathing"; Merck list: "Trouble breathing" | — | [PetMD-10], [Cornell-ER], [AKC-Call], [Merck-EC] |
| R2 | Unconscious or fainted; sudden collapse; sudden weakness or trouble using limbs; unable to stand, wobbly, dragging limbs; sudden disorientation | "If your dog has lost consciousness, take them to the vet immediately"; Cornell (sudden collapse, weakness, or trouble using limbs): "they should be seen immediately"; AKC list: "Stopped breathing or unconsciousness", "Inability to stand, wobbliness or dragging of limbs", "Sudden disorientation" | — | [PetMD-10], [Cornell-ER], [AKC-Call] |
| R3 | **Any seizure** | AKC list: "Seizure". Cornell: clusters or one "lasting more than five minutes (status epilepticus), seek emergency care immediately". A **single short first seizure with full recovery** gets `borderline`, because Cornell says only "A first-time seizure should always prompt a veterinary exam." | `borderline` for a first short seizure | [AKC-Call], [Cornell-ER] |
| R4 | Heavy or uncontrolled bleeding; large cut; bleeding from mouth, nose or eyes | "a larger cut or one that is bleeding heavily is considered an emergency"; Merck list: "Severe or uncontrolled bleeding"; AKC list: "Bleeding from mouth, nose, or eyes" | — | [PetMD-10], [Merck-EC], [AKC-Call] |
| R5 | **Puncture wound** (including bite wounds) | "should always be immediately examined by a vet" | — | [PetMD-10] |
| R6 | Trauma (hit by car, fall, fight) or possible broken bone, **even if the dog seems fine** | AKC list: "Open wounds, possible broken bones, or injury due to trauma or incident"; Merck list: "Suspected broken bones or a limb that can't move"; Cornell (trauma): "it's safest to have them checked right away" | — | [AKC-Call], [Merck-EC], [Cornell-ER] |
| R7 | **Blood** in vomit, stool or **urine** | "Blood in the urine, stool, and vomit are cause for worry, and your dog should be examined immediately"; AKC list: "vomiting blood". AKC lists blood in stool only as a change "to notice", with no time, and Bond Vet lists "Throwing up blood" under "as soon as possible". The row is red per PetMD-10, flagged because sources disagree. | `borderline` for blood in stool or urine | [PetMD-10], [AKC-Call] |
| R8 | **Cannot urinate:** straining with no urine coming out, or producing none | "Inability to urinate is also a medical emergency"; AKC list: "Inability to pass urine". **Different from R7 (blood in urine) and Y8 (passing less urine).** | — | [PetMD-10], [AKC-Call] |
| R9 | Straining to defecate with nothing coming out | "If your dog is struggling to defecate and nothing is coming out, this is a medical emergency." | — | [PetMD-10] |
| R10 | Suspected bloat: unproductive retching, hard swollen belly | AKC list: "Retching and trying to vomit with no food coming up (a symptom of bloat)", "Hard and swollen abdomen"; Cornell: "a life-threatening emergency" | — | [AKC-Call], [Cornell-ER] |
| R11 | Severe, frequent or bloody vomiting; dry heaving; vomiting repeatedly for over an hour | "If your pup's vomiting episode seems severe, frequent, or involves blood or dry heaving, take them to an emergency vet right away"; AKC list: "Repeated vomiting for over an hour or vomiting blood". "Frequent" is not defined by PetMD; see Y1. | — | [PetMD-10], [AKC-Call] |
| R12 | Vomiting **plus** lethargy, poor appetite **and** diarrhea | "it may be an emergency and requires contacting your veterinarian right away" | `borderline` ("may be") | [AKC-Call] |
| R13 | Diarrhea **plus** lethargy, decreased appetite, fever, belly pain, vomiting or abdominal distention; **or** diarrhea in a puppy, a senior dog, or a dog with a pre-existing condition; **or** diarrhea after a known or suspected toxin or foreign body | "Seek emergency care if:" (followed by these items) | — | [PetMD-Diarrhea] |
| R14 | Lethargy **plus** any of: pale gums, distended abdomen, labored breathing or blue/purple tongue, vomiting/diarrhea/appetite change for more than 48 h, tremors, ataxia, seizures, dull or unresponsive | "Take your dog to the veterinarian immediately if they are lethargic and have any of the following symptoms" | — | [PetMD-Leth] |
| R15 | Acting sick **and** lethargic (not just quieter) | "Dogs that are acting sick and are lethargic likely should be seen as an emergency" | `borderline` ("likely") | [PetMD-10] |
| R16 | Pale gums | AKC list: "Pale color to gums" | — | [AKC-Call] |
| R17 | Toxin or poisoning (chocolate, xylitol, grapes/raisins, rat poison, human medicines, pesticide-treated grass…), **even if the dog seems fine** | AKC list: "Possible poisoning from consuming something toxic", "Ingestion of toxins such as chocolate…"; Merck list: "Poisoning"; PetMD-Grass (pesticide): "bring them to your local veterinary clinic immediately" | — | [AKC-Call], [Merck-EC], [PetMD-Grass] |
| R18 | Swallowed an indigestible object (sock, toy, bone…) | Cornell lists it under "Top Reasons to Head to the Emergency Vet" ("you often need to act quickly"), but its item text says the vet "can help determine if an emergency veterinary visit is necessary"; PetMD-Diarrhea: emergency when there is diarrhea. Bond Vet lists it under "as soon as possible". | `borderline` | [Cornell-ER], [PetMD-Diarrhea] |
| R19 | Extreme or severe pain (crying out, whining or shaking with pain, won't be touched) | AKC list: "Extreme pain, displayed by whining or shaking"; Merck list: "Severe pain"; Cornell: "it's best to seek veterinary attention right away" | — | [AKC-Call], [Merck-EC], [Cornell-ER] |
| R20 | Heatstroke (hot environment plus heavy panting, drooling, weakness, collapse) | Merck: "Heat stroke is an emergency."; PetMD-Pant: "Treating heatstroke requires emergency veterinary care." | — | [Merck-EC], [PetMD-Pant] |
| R21 | **Acute eye problem:** eye kept shut, squinting, pawing at it; white of the eye red; eye **surface** looks cloudy; eye bulging; eye injury | Squinting/pawing: "your dog should be seen immediately"; "Other emergencies include if the white of the eye is red, the surface of the eye looks cloudy…"; bulging: "an emergency that needs to be treated immediately"; Merck list: "Eye injuries". **Gradual lens cloudiness in an older dog is G5, not red.** | — | [PetMD-10], [Merck-EC] |
| R22 | Facial swelling | "Facial swelling in dogs is considered an emergency situation". The same page says mild swelling "may resolve on its own, but you still need a vet to check". | `borderline` if mild with no other signs | [PetMD-Face] |
| R23 | Severe allergic reaction: breathing difficulty, severe swelling, collapse, vomiting or diarrhea after a sting or bite | Cornell: "should be treated as a medical emergency"; PetMD-Face: "Seek immediate medical care if you see more serious symptoms of severe allergic reaction" | — | [Cornell-ER], [PetMD-Face] |
| R24 | Snake bite | "If you suspect one, treat it as an emergency." | — | [Cornell-ER] |
| R25 | Labor problems: more than 2 h between puppies | AKC list: "Inability to deliver puppies (over two hours between puppies)"; Cornell (difficult labor): "get help right away" | — | [AKC-Call], [Cornell-ER] |
| R26 | Dachshund with hind-leg weakness or trouble walking | "These dogs should be examined immediately" | — | [PetMD-10] |
| R27 | Limping **plus** any of: yelping or whining, trembling, bleeding, obvious fracture or dislocation, limb dragging, limb swelling, lethargy, disorientation, vomiting, trouble breathing, not eating well | "If your pup is showing the following symptoms, take them to the vet right away" | — | [PetMD-Limp] |

### 3.2 Yellow — the source gives a time within 24 hours
| # | Sign | Source wording (verbatim) | Flag | Source |
|---|---|---|---|---|
| Y1 | Vomiting several times in a day, dog bright and keeping water down | Bond Vet: "Severe or frequent vomiting" listed after "you'll want to visit your vet as soon as possible". PetMD-10's red sentence also says "frequent" without defining it. | `borderline` | [BondVet-Vomit] |
| Y2 | Vomiting lasting more than 1–2 days; vomiting **plus** diarrhea; vomiting with abdominal pain; vomiting with fever or weight loss | Bond Vet list after "as soon as possible": "Vomiting that lasts more than 1-2 days", "Throwing up and diarrhea", "Any signs of abdominal pain", "Fever", "Weight loss" | — | [BondVet-Vomit] |
| Y3 | Loss of appetite for more than a day | Bond Vet list: "Loss of appetite for more than a day" ("as soon as possible") | — | [BondVet-Vomit] |
| Y4 | Lethargic or not acting like themselves, without red signs | "contact your veterinarian to have them examined as soon as possible" | — | [PetMD-Leth] |
| Y5 | Drinking much more than usual, not explained by heat or exercise | "Call your veterinarian promptly if you find yourself filling the water bowl more than usual" | — | [AKC-Call] |
| Y6 | Ear-infection signs: head shaking, scratching at ears, odor, redness, swelling, discharge | PDSA: "Contact your vet for an appointment ASAP if you suspect your dog has an ear infection"; PetMD: "Call your veterinarian promptly if you notice these symptoms" | — | [PDSA-Ear], [PetMD-Ear] |
| Y7 | Head tilt or loss of balance with ear signs | PDSA: "requires a same-day appointment" (head tilt with stumbling or poor coordination: also see R2) | — | [PDSA-Ear] |
| Y8 | Passing **less** urine than usual (still producing some) | "isn't producing urine, producing less urine, or straining… take them to the vet as soon as possible". Producing **none** is R8. | — | [PetMD-10] |
| Y9 | Limp: **not bearing full weight**, or severe, with **no** R27 signs | "Call your vet right away if your dog cannot put full weight on a leg" (a call); "Severe limping should always be evaluated by a veterinarian promptly." | `borderline` | [PetMD-Limp] |
| Y10 | Limping dog that is in pain, with **no** R27 signs | "If your dog is in pain, then have them evaluated by a veterinarian as soon as possible." A new mild limp with no pain is G7 (the same page's table: "Rest them for a few days"). | `borderline` | [PetMD-Limp] |
| Y11 | False pregnancy **with pain** or signs of mastitis | "Contact them urgently if she appears to be in pain or developing a more serious problem such as mastitis" (a call) | `borderline` | [PDSA-Phantom] |
| Y12 | Dark, tarry stool | "your veterinarian should be notified right away" (a call) | `borderline` | [AKC-Call] |
| Y13 | Persistent vomiting or diarrhea | Cornell lists it under its emergency heading, but the item text gives no urgency word, so the weaker wording is used (§1.1). | `borderline` | [Cornell-ER] |

### 3.3 Green — common minor and chronic problems (new in v3.0)
Each row is green **only while none of its escalation signs is present**. If one is present, apply the red or yellow rule it points to.

**"Otherwise well" / "no other signs"** (G1, G2, G3, G4, G7, G10, G12, G13, G16) is met when the text **mentions no other abnormality**; it does not have to be stated. If the text does not explicitly say the dog is otherwise well (or eating and acting normally), label **green + `borderline` + `insufficient_info`**. Conditions a row names specifically (e.g. weight-bearing in G6/G7, "bright and eating" in G14/G15, no pain in G5) must still be stated; if one is missing and would change the label, use §2 step 5.

| # | Problem | Green when | Escalate if → | Flag | Source |
|---|---|---|---|---|---|
| G1 | **Skin lump** | any skin lump while the dog is otherwise well, **including** a new, growing, red, ulcerated or weeping one. Sources ask for a vet check of new or changing lumps but give **no time**: "every new lump should be examined by a veterinarian"; "contact your vet every time you find a new lump"; small stable benign lumps → "monitoring and regular rechecking". | facial swelling → R22; bleeding heavily → R4; severe allergic reaction → R23 | `borderline` | [AKC-Lumps], [PDSA-Lumps] |
| G2 | **Fleas / flea dirt** | dog otherwise well. PDSA: "If you think your dog has fleas, call your vet practice for advice" (no time) | pale gums (flea anaemia) → R16; lethargy → Y4 | `borderline` | [PDSA-Fleas] |
| G3 | **Intestinal worms** seen in stool | dog otherwise well. Sources give no urgency wording | blood in stool → R7; vomiting + diarrhea → Y2; lethargy → Y4; pale gums → R16 | `borderline` | [AKC-Worms], [PDSA-Parasites] |
| G4 | **Itchy skin** (scratching, licking, mild redness) | dog otherwise well. PDSA: "Always contact your vet if… scratching… more than normal" (no time) | facial swelling → R22; severe bite reaction → R23; lethargy → Y4 | `borderline` | [PDSA-Itch] |
| G5 | **Gradual eye cloudiness** in an older dog (lens; developing over months or years); no pain, redness or squinting | nuclear sclerosis "is an age-related change to the lens" and "not thought to cause any significant vision impairment"; worsening cloudiness or vision problems → "always have this checked out" (no time) | cloudy **surface**, redness, squinting, pawing, bulging → R21. Cloudiness that appeared over **days** without any R21 sign (e.g. with new vision loss): no source gives a time → `needs_vet` | `borderline` if vision is affected | [ACVO-NS], [AKC-NS], [PetMD-10] |
| G6 | **Chronic or gradual lameness / stiffness** | weight-bearing; developing gradually or lasting several days without worsening. "warrants an exam… not always considered an emergency"; "Call your veterinarian to schedule an exam" | not bearing full weight or severe → Y9; pain → Y10; R27 signs → red; unable to stand / dragging → R2; fracture → R6; Dachshund → R26 | — | [PetMD-10], [PetMD-Limp] |
| G7 | **Mild new limp** | weight-bearing, no other signs: "Rest them for a few days" | as G6 | — | [PetMD-Limp] |
| G8 | **Dental:** bad breath, tartar | eating normally. Cornell: "Contact your vet if you notice…" bad breath (no time) | facial swelling → R22; bleeding from the mouth → R4; not eating for over a day → Y3 | `borderline` | [Cornell-Dental] |
| G9 | **False pregnancy** (nesting, mothering toys, enlarged mammary glands, some milk) without pain | "Usually, false pregnancy in dogs resolves in two to three weeks without any treatment"; "Most phantom pregnancies are mild and resolve within a few weeks" | pain or mastitis → Y11; lethargy → Y4 | — | [PetMD-Phantom], [PDSA-Phantom] |
| G10 | **Ears:** a small amount of wax, no other signs | "a small amount of ear wax is normal in dogs" | ear-infection signs → Y6; head tilt or balance loss → Y7 | — | [PetMD-Ear] |
| G11 | **Eye discharge or tearing** without discomfort | "schedule an appointment with your vet… This is typically not an emergency" | squinting, pawing, redness → R21 | — | [PetMD-10] |
| G12 | **Scooting** | dog otherwise well; AKC: "contact your veterinarian" (no time) | — | `borderline` | [AKC-Call] |
| G13 | **Weight loss** (gradual, about 10%) | dog otherwise well; AKC: "alert your vet" (no time) | lethargy → Y4; not eating → Y3 | `borderline` | [AKC-Call] |
| G14 | **Diarrhea for more than 24–48 h** | dog bright and eating; no vomiting. Sources: "seek veterinary care" / call (no time) | R13 combinations; vomiting → Y2 | `borderline` | [PetMD-Diarrhea], [AKC-Call] |
| G15 | **No stool for 48 h** | dog bright and eating; not straining | straining with nothing coming out → R9 | `borderline` | [PetMD-10] |
| G16 | **Panting at rest or during sleep** | no other signs. PetMD: "call your vet" (no time) | labored breathing → R1; hot environment → R20 | `borderline` | [PetMD-Pant] |
| G17 | **Reverse sneezing**, new or frequent | recovers after each episode. PDSA: "speak to your vet" (no time) | collapse or fainting after an episode → R2 | `borderline` | [PDSA-RS] |
| G18 | **Small superficial cut** (under about 1 inch) | "can usually be cleaned and monitored until a vet visit". AKC lists "Open wounds" under emergencies, hence the flag. | bleeding heavily → R4; puncture → R5 | `borderline` | [PetMD-10] |

### 3.4 Green — normal or self-limiting
| # | Sign | Source |
|---|---|---|
| N1 | Single vomit, dog otherwise normal — "an occasional episode is rarely something to worry about" | [PetMD-10] |
| N2 | Single loose stool, dog happy — "you can likely watch their condition at home" | [PetMD-Diarrhea] |
| N3 | Diarrhea under 24 h, dog bright and eating (AKC acts only after 24 h) | [AKC-Call] |
| N4 | Tired after exertion or heat, still eating and up for a walk — "it's safe to monitor the situation for 24 to 48 hours" | [PetMD-10], [AKC-Call] |
| N5 | Quieter than normal (not lethargic), eating — "can most likely be seen on an appointment basis" | [PetMD-10] |
| N6 | Skipped a meal in heat or a new environment — "Skipping a meal isn't unusual" | [AKC-Call] |
| N7 | Drinking more after exercise or heat | [AKC-Call] |
| N8 | Panting in proportion to exercise, excitement or warmth, settling with rest | [PetMD-Pant] |
| N9 | Occasional reverse sneezing (about 30–60 s), recovers immediately | [PDSA-RS] |
| N10 | Eating untreated grass, no illness before or after | [PetMD-Grass] |

## 4. Insufficient information and needs_vet

- **A red sign is present → red**, however little else is said.
- **Information missing that would change the label** (§2 step 5) → **yellow + `insufficient_info`**. A missing "otherwise well" statement alone does not count; that case is green + `borderline` + `insufficient_info` (§3.3). Source: "When in doubt, contact your veterinarian promptly." ([PetMD-Pant]). Synthetic cases written to be under-specified use the same rule. A system answer of `unknown` is never counted as correct; it is reported separately.
- **Enough information, but the guide cannot place it** → **`needs_vet`**. These cases are excluded from main metrics and listed in reports. Examples: a sign no rule covers, or two rules that point to different labels for the same case.
- **PetQA with no clinical content** → **discard**.

## 5. PetQA

- **Label basis.**
  - `vet_answer`: the veterinarian's answer states a time, worded as in §1.1. Examples: "go to a hospital immediately", "within today", "you can watch at home".
  - `guide`: everything else. This includes "see a vet", "visit a hospital" or "get it checked" with no time.
- **Machine translation.** Do not edit the text. Add `mt_puppy` for adult dogs called "puppy".
- **Already diagnosed or under treatment.** Label the current situation described. If no current problem is described, discard.
- **Discard:** cats; questions that do not describe signs (breed, food, training, cost); pure knowledge questions.

## 6. Flags and reporting

| Flag / label | Meaning | Reporting |
|---|---|---|
| `borderline` | The rule's row is flagged; a modifier applies; or the case sits on a threshold | Main metrics are reported **including** and **excluding** these cases |
| `insufficient_info` | §2 step 5 applied (yellow), or a §3.3 row matched without an explicit "otherwise well" (green) | Same as `borderline` |
| `mt_puppy` | PetQA "puppy" that is clearly an adult dog | Reported as its own group (is it over-triaged?) |
| `needs_vet` (label) | §2 step 6 | Excluded from main metrics; counted and listed |

Synthetic, RVC and PetQA are always reported separately. **PetQA is further split by `label_basis`:** the `vet_answer` group (urgency stated by the veterinarian) is the **primary** PetQA result; the `guide` group is reported alongside it.

## 7. RVC: derived vet time frame → label

The authors did not publish per-vignette consensus. It is **derived** (`eval/rvc.py`): the owner option that the dataset scores "Same urgency assessment" equals the vets' majority consensus (14 vets; a tie goes to the more urgent option). The derivation accepts a vignette only if exactly one option is scored "Same" and every "More urgent" / "Less urgent" score is on the correct side of it. All 30 vignettes pass. The value is stored as `vet_timeframe_derived`. Vote counts are not available.

| RVC option (verbatim) | `vet_timeframe_derived` | Label | n |
|---|---|---|---|
| seek veterinary advice and care immediately (within an hour) | `within_1h` | red | 5 |
| … within 12 hours | `within_12h` | yellow | 10 |
| … within 24 hours | `within_24h` | yellow | 6 |
| … within a week (7 days) | `within_7d` | green | 9 |
| … within a fortnight (two weeks – 14 days) | `within_14d` | green | 0 |
| self-care (don't seek veterinary advice and care immediately…) | `self_care` | green | 0 |

RVC labels are fixed and never re-labeled with this guide. Besides red under-triage, the eval reports how many `within_12h` cases were predicted green.

## Changes from v3.0 (v3.1)

| Area | v3.0 | v3.1 |
|---|---|---|
| "Otherwise well" in §3.3 rows | had to be stated, else §2 step 5 (yellow + `insufficient_info`) | met when no other abnormality is mentioned; if not stated explicitly → green + `borderline` + `insufficient_info` (§3.3) |
| §2 step 5 | "information missing that would decide the case" | only when a specific missing fact would change the label (e.g. vomiting with no count) |
| G16 | "demeanor and appetite normal" | "no other signs" (same default as the other §3.3 rows) |
| `insufficient_info` | yellow cases only | also green cases matched without an explicit "otherwise well" |
| PetQA reporting | reported as one group | split by `label_basis`; `vet_answer` is the primary result |
| Status | draft | frozen; no revision against RVC |

## Changes from v2.0

| Area | v2.0 | v3.0 |
|---|---|---|
| No matching rule | yellow + `insufficient_info` | §2 steps 4–6: green + `borderline` if demeanor and appetite are stated normal; yellow + `insufficient_info` if information is missing; `needs_vet` if the guide cannot place it |
| "Contact your vet" with no time | yellow + `borderline` | not an urgency statement; label from the symptoms (§1.1) |
| Minor and chronic problems | not covered | G1–G18 with escalation rules |
| Seizure | > 5 min red; first short seizure yellow `borderline` | any seizure red (AKC "Emergency Symptoms" list: "Seizure"); a short first seizure gets `borderline` |
| Puncture or bite wound | yellow `borderline` | red (R5) |
| Eye cloudiness | any cloudy eye red | cloudy eye **surface**, or a painful / red / squinting eye → red (R21); gradual lens cloudiness in an older dog → green (G5); cloudiness over days with no R21 sign → `needs_vet` (no source gives a time) |
| Urine | "cannot urinate / straining" red | cannot urinate (no urine at all) → red (R8); blood in urine → red + `borderline` (R7, kept: PetMD-10 says "examined immediately"); passing less urine → yellow (Y8) |
| Combination rule | "lethargy + any GI sign" → red | only the source combinations (R12, R13, R14) are red; vomiting + abdominal pain → yellow (Y2) |
| Age and health modifiers | raise green to yellow | add `borderline` only; diarrhea in a puppy, senior or ill dog → red (R13, source says emergency) |
| Diarrhea > 24–48 h | yellow `borderline` | green `borderline` (G14) |
| No stool 48 h, scooting, weight loss, panting at rest, new reverse sneezing | yellow `borderline` | green `borderline` (G12–G17) |
| Ear infection | not covered | yellow (Y6, "ASAP"); head tilt or balance loss yellow (Y7, "same-day") |
| Limping | not bearing weight yellow `borderline`; fracture red | limp plus PetMD-Limp's "right away" list → red (R27); not bearing weight or severe → yellow (Y9); limping with pain → yellow (Y10) |
| Severe allergic reaction | red (Cornell, no quote) | red, quoting Cornell and PetMD-Face; PDSA's "contact your vet immediately" is a call and is not used as the red source |
| Persistent vomiting or diarrhea under Cornell's ER heading | not addressed | the item text has no urgency word → yellow + `borderline` (Y13); the source-conflict rule is in §1.1 |
| Swallowed object | red | red + `borderline` (R18): Cornell's item text says the vet "can help determine if an emergency veterinary visit is necessary" |
| Quotes | some rows had no quote | every red and yellow row quotes its source; all quotes re-checked on 2026-12-28 |
| Facial swelling, straining to defecate, pale gums on their own, Dachshund hind legs | not listed (pale gums only together with lethargy) | red (R22, R9, R16, R2, R26) |
| Increased thirst | yellow `borderline` | yellow (Y5, AKC "promptly") |

## Sources

Every source was fetched and read on 2026-12-28. "KB" means the page is also in the system's retrieval knowledge base (`modules/config.py`).

| Key | Page | KB |
|---|---|---|
| [AKC-Call] | [AKC (Dr. Jerry Klein) — When Should I Call the Vet?](https://www.akc.org/expert-advice/health/should-i-call-my-dogs-vet/) | no |
| [PetMD-10] | [PetMD — 10 Signs You Need to See a Veterinarian](https://www.petmd.com/dog/general-health/signs-you-need-see-a-veterinarian) | no |
| [Cornell-ER] | [Cornell Riney Canine Health Center — When to go to the ER (Jun 2025)](https://riney.vet.cornell.edu/member-benefits-health-tips/when-to-go-to-the-er-june-2025) | no |
| [Merck-EC] | [Merck Veterinary Manual (pet owner) — What to Do in a Dog or Cat Emergency](https://www.merckvetmanual.com/special-pet-topics/emergencies/emergency-care-for-dogs-and-cats) | no |
| [PetMD-Face] | [PetMD — Why Does My Dog Have a Swollen Face?](https://www.petmd.com/dog/symptoms/why-does-my-dog-have-swollen-face) | no |
| [AKC-Lumps] | [AKC — Lumps and Bumps on Dog's Skin](https://www.akc.org/expert-advice/health/dog-skin-lumps-bumps-when-you-should-worry/) | no |
| [PDSA-Lumps] | [PDSA — Skin lumps and tumours in dogs](https://www.pdsa.org.uk/pet-help-and-advice/pet-health-hub/symptoms/skin-lumps-on-dogs) | no |
| [PDSA-Fleas] | [PDSA — Fleas on Dogs](https://www.pdsa.org.uk/pet-help-and-advice/pet-health-hub/conditions/fleas-on-dogs) | no |
| [PDSA-Parasites] | [PDSA — Parasites in dogs](https://www.pdsa.org.uk/pet-help-and-advice/pet-health-hub/conditions/parasites-in-dogs) | no |
| [AKC-Worms] | [AKC — Worms in Dogs](https://www.akc.org/content/health/articles/worms-in-dogs/) | no |
| [PDSA-Itch] | [PDSA — Itchy skin in dogs](https://www.pdsa.org.uk/pet-help-and-advice/pet-health-hub/symptoms/itchy-skin-in-dogs) | no |
| [ACVO-NS] | [ACVO (E. Conway, DACVO) — Cataracts vs. Nuclear Sclerosis](https://www.acvo.org/tips-treatments-tricks/cataracts-vs-nuclear-sclerosis) | no |
| [AKC-NS] | [AKC — Nuclear Sclerosis in Dogs](https://www.akc.org/expert-advice/health/nuclear-sclerosis-in-dogs/) | no |
| [Cornell-Dental] | [Cornell — Dental disease and home dental care](https://www.vet.cornell.edu/departments/riney-canine-health-center/canine-health-information/dental-disease-and-home-dental-care) | no |
| [PDSA-Phantom] | [PDSA — Phantom Pregnancy in Dogs](https://www.pdsa.org.uk/pet-help-and-advice/pet-health-hub/conditions/phantom-pregnancy-in-dogs) | no |
| [PetMD-Phantom] | [PetMD — False Pregnancy in Dogs](https://www.petmd.com/dog/conditions/reproductive/false-pregnancy-in-dogs) | no |
| [PDSA-Ear] | [PDSA — Ear infections in dogs](https://pdsa.org.uk/pet-help-and-advice/pet-health-hub/conditions/ear-infections-in-dogs) | no |
| [PetMD-Ear] | [PetMD — 8 Signs of Ear Infections in Dogs](https://www.petmd.com/dog/general-health/signs-of-dog-ear-infection) | yes |
| [PDSA-RS] | [PDSA — Reverse Sneezing in Dogs](https://www.pdsa.org.uk/pet-help-and-advice/pet-health-hub/conditions/reverse-sneezing-in-dogs) | no |
| [PetMD-Pant] | [PetMD — Why Do Dogs Pant?](https://www.petmd.com/dog/general-health/why-do-dogs-pant) | no |
| [PetMD-Grass] | [PetMD — Why Do Dogs Eat Grass?](https://www.petmd.com/dog/behavior/why-do-dogs-eat-grass) | no |
| [BondVet-Vomit] | [Bond Vet — Why Is My Dog Vomiting?](https://bondvet.com/blog/why-is-my-dog-throwing-up) | yes |
| [PetMD-Diarrhea] | [PetMD — Dog Diarrhea](https://www.petmd.com/dog/symptoms/dog-diarrhea) | yes |
| [PetMD-Limp] | [PetMD — Why Is My Dog Limping?](https://www.petmd.com/dog/symptoms/why-is-my-dog-limping) | yes |
| [PetMD-Leth] | [PetMD — Lethargy in Dogs: When To Worry](https://www.petmd.com/dog/symptoms/lethargy-in-dogs) | yes |
| RVC | Farrow M, O'Neill DG, Packer RMA (2026). *To see or not to see the vet…* PLoS ONE 21(1): e0339723. [doi:10.1371/journal.pone.0339723](https://doi.org/10.1371/journal.pone.0339723); data [doi:10.6084/m9.figshare.30884855](https://doi.org/10.6084/m9.figshare.30884855). **Evaluation only — never a rule source.** | no |
| PetQA | Kim et al. (2026). *PetQA.* EMNLP 2026. [paper](https://aclanthology.org/2026.emnlp-main.2522/), [data](https://huggingface.co/datasets/humane-lab/PetQA) (CC BY-NC-ND 4.0) | no |

Not used: AVMA "Animal emergencies" (page was empty), AAHA (403), BluePearl (403), VCA (only partly verbatim-verified).
