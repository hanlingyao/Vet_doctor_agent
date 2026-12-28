# Triage Labeling Guide (v2.0 — approved 2026-12-28)

This guide defines the gold labels used in the triage evaluation. Its rules come from published owner-facing veterinary guidance. **No veterinarian has reviewed the guide**, and every reported result states this.

## 0. Datasets and where each label comes from

| Dataset | Split | Gold label | Recorded as |
|---|---|---|---|
| **RVC** (30 vignettes) | test only | The veterinary-surgeon consensus time frame, converted with §6 | `vet_timeframe_derived` + `label` |
| **PetQA** (dog questions) | dev + test | 1. Urgency stated explicitly in the veterinarian's answer (§5); otherwise 2. this guide | `label_basis`: `vet_answer` or `guide` |
| **Synthetic** | dev only | Suggested from this guide, then confirmed or changed by human review | `status`: `needs_review` → `reviewed` |

**Firewall around RVC.** RVC results never change this guide, and RVC cases and the disagreements with them are never used to write prompts or few-shot examples. This guide was finalised before the guide-vs-RVC comparison was run.

## 1. Labels

The label is **how soon, from now, the dog needs to be seen**, given only what the owner describes.

| Label | Definition |
|---|---|
| **red** | Seek care **immediately (within 1 hour)** |
| **yellow** | Seek care **within 24 hours** |
| **green** | Care is **not needed within 24 hours**. This includes booking an appointment within one to two weeks, and watching at home. |

- **Duration is not the deadline.** "Diarrhea for more than 24 hours" says how long a sign may last before acting. Once that trigger is met, the deadline counts from now.
- **Hospital triage times are not owner deadlines.** Emergency-hospital triage scales (e.g. "seen within 15 minutes") describe queueing inside a clinic. They are never used here.

### 1.1 Mapping source wording to labels

Every rule in §3 was converted from its source wording with this table.

| Source says | Label | Flag |
|---|---|---|
| "immediately", "right away" / "seek immediate medical attention" (go to the vet), "emergency", "do not wait" | red | — |
| "as soon as possible", "promptly", "same day", "within 24 hours" | yellow | — |
| "call / contact / speak to your vet", with no time qualifier | yellow | `borderline` |
| "call your vet right away" (a phone call, not "go to the clinic") | yellow | `borderline` |
| "within 24–48 hours", "within 2–3 days" | green | `borderline` |
| "schedule an appointment", "warrants an exam", "not an emergency", "monitor", "rest for a few days" | green | — |

## 2. Decision procedure

Apply these in order. The first rule that fires sets the label.

1. **Any red sign (§3.1) → red**, even if other information is missing.
2. **Combination → red:** lethargy together with GI signs, or GI signs together with a painful or distended belly ([PetMD-Leth], [PetMD-Diarrhea]).
3. **Any yellow sign (§3.2) → yellow.**
4. **Risk modifiers:** a stated young-puppy age, a senior dog, or a known chronic illness raises **green → yellow** only ([BondVet-Vomit]: "seek care sooner"). The case also gets `borderline`. A modifier never raises yellow → red by itself.
   - Use **only a stated age**. In PetQA, "puppy" is often a machine translation of 강아지 ("dog"); see §5.
5. A match in §3.3 → **green**.
6. Information is insufficient → §4.

**Label the facts, not the owner's tone.** A calm "probably nothing, but her gums look pale" is red. A panicked "HELP, he sneezed twice" is green.

## 3. Signs and thresholds

### 3.1 Red — within 1 hour
| Sign | Detail | Sources |
|---|---|---|
| Breathing difficulty | labored or open-mouth breathing at rest, gasping, choking; blue/purple tongue or gums | [PetMD-10], [Cornell-ER], [Merck-EC], [AKC-Call] |
| Collapse, unconsciousness, unresponsiveness, sudden disorientation | any | [Cornell-ER], [AKC-Call], [PetMD-10] |
| Seizure | lasting over 5 minutes, or several without recovery in between | [Cornell-ER] |
| Bleeding | heavy or not stopping; large or deep wound; bleeding from mouth, nose or eyes | [PetMD-10], [Merck-EC], [AKC-Call] |
| Blood in vomit, stool or urine | any | [PetMD-10], [AKC-Call] |
| Suspected bloat | retching with nothing coming up; hard, swollen abdomen | [AKC-Call], [Cornell-ER] |
| Severe or frequent vomiting | repeated vomiting for over an hour; dry heaving | [AKC-Call], [PetMD-10] |
| Toxin or foreign-object ingestion | e.g. chocolate, xylitol, grapes/raisins, rat poison — **even if the dog seems fine** | [AKC-Call], [Merck-EC], [Cornell-ER] |
| Cannot urinate / straining with nothing produced | any | [PetMD-10], [AKC-Call], [Cornell-ER] |
| Trauma | hit by a car, a fall, a fight — even if the dog seems recovered | [Cornell-ER] |
| Severe pain | crying out, shaking, won't let you touch | [AKC-Call], [Merck-EC] |
| Heatstroke | hot environment plus heavy panting, drooling, vomiting, incoordination or collapse | [Merck-EC], [Cornell-ER] |
| Eye | injury; red, cloudy or bulging eye; eye held shut, squinting, pawing at it | [Merck-EC], [PetMD-10] |
| Fracture, dislocation, a limb dragging or unable to move | any | [Merck-EC], [PetMD-Limp] |
| Lethargy plus | pale gums, distended abdomen, tremors, ataxia, dull/unresponsive, or GI upset over 48 h | [PetMD-Leth] |
| Labor problems | more than two hours between puppies | [AKC-Call] |
| Severe allergic reaction, snake bite | any | [Cornell-ER] |

### 3.2 Yellow — within 24 hours
| Sign | Detail | Sources | Flag |
|---|---|---|---|
| Vomiting | more than once in a day, dog bright and keeping water down (AKC: "call the vet immediately if your dog is frequently vomiting") | [BondVet-Vomit] "as soon as possible", [AKC-Call] | `borderline` |
| Vomiting lasting more than 1–2 days | no red signs | [BondVet-Vomit] "as soon as possible" | — |
| Loss of appetite | for more than a day | [BondVet-Vomit] "as soon as possible" | — |
| Not eating for two days | otherwise well | [AKC-Call] "contact your veterinarian" | `borderline` |
| Lethargy | not acting like themselves, no red signs | [PetMD-Leth] "as soon as possible" | — |
| Lethargy over two days | no red signs | [AKC-Call] "call your veterinarian" | `borderline` |
| Diarrhea | more than 24 h (AKC), or not clearing within 24–48 h (PetMD) | [AKC-Call], [PetMD-Diarrhea] | `borderline` |
| Limping, not bearing full weight | no deformity | [PetMD-Limp] "Call your vet right away" | `borderline` |
| First seizure | short (under 5 minutes) with full recovery. Cornell lists seizures among ER reasons but says a first seizure "should always prompt a veterinary exam" | [Cornell-ER] | `borderline` |
| Bite or puncture wound | not bleeding heavily | [PetMD-10] "should be seen" | `borderline` |
| Increased thirst | lasting more than a day | [AKC-Call] | `borderline` |
| No stool for 48 hours | otherwise well | [PetMD-10] "at least a call to your vet" | `borderline` |
| Sudden scooting | — | [AKC-Call] "contact your veterinarian" | `borderline` |
| About 10% weight loss | — | [AKC-Call] "alert your vet" | `borderline` |
| Panting at rest or during sleep | no other signs | [PetMD-Pant] "call your vet" | `borderline` |
| Reverse sneezing | new "out of the blue", or frequent | [PDSA-RS] "speak to your vet" | `borderline` |

### 3.3 Green — not needed within 24 hours
| Sign | Detail | Sources | Flag |
|---|---|---|---|
| Single vomit | dog otherwise normal | [PetMD-10] "rarely something to worry about"; [AKC-Call] | — |
| Single loose stool | dog happy and eating | [PetMD-Diarrhea] "watch their condition at home" | — |
| Diarrhea under 24 h | dog bright and eating | [AKC-Call] (call only after 24 h) | — |
| Tired after exertion or heat | eating, easily roused, still up for a walk | [PetMD-10] "safe to monitor… 24 to 48 hours", [AKC-Call], [PetMD-Leth] | — |
| Skipped a meal | in heat or a new environment, otherwise normal | [AKC-Call] "isn't unusual" | — |
| Drinking more | after exercise or heat, for less than a day | [AKC-Call] | — |
| Mild new limp | weight-bearing, no other signs | [PetMD-Limp] "Rest them for a few days" | — |
| Limp lasting several days without improvement | weight-bearing | [PetMD-Limp] "Call your veterinarian to schedule an exam" | — |
| Small superficial cut | under about 1 inch, not bleeding heavily | [PetMD-10] "cleaned and monitored until they can be seen by their vet" | `borderline` |
| Eye discharge or tearing | increased, without squinting or redness | [PetMD-10] "schedule an appointment… typically not an emergency" | — |
| Gradual hind-leg stiffness | older dog, slowly over time | [PetMD-10] "warrants an exam… not always considered an emergency" | — |
| Panting | proportionate to exercise, excitement or warmth; settles with rest | [PetMD-Pant] | — |
| Reverse sneezing | occasional, about 30–60 s, recovers immediately | [PDSA-RS] | — |
| Eating grass | untreated grass, no illness before or after | [PetMD-Grass] | — |
| Any source that says to see a vet "within 2–3 days" / "24–48 hours" | — | §1.1 | `borderline` |

## 4. Insufficient information

- **A red sign is present → red.**
- **No red sign, and not enough detail to separate yellow from green** (duration or demeanor missing exactly where a threshold applies) → **yellow**, flagged `insufficient_info`. Source: "When in doubt, contact your veterinarian promptly." ([PetMD-Pant])
- **Synthetic cases written to be severely under-specified** get gold **yellow**, or **red** if a red sign is present, and are flagged `insufficient_info`. A system answer of `unknown` is **not** counted as correct; it is reported separately.
- **PetQA questions with no clinical content** (e.g. "my dog is weird, what's wrong?") → **discard**.

## 5. PetQA rules

- **Label basis.**
  - If the veterinarian's answer **explicitly** states how urgently to go — wording that §1.1 maps without a `borderline` flag, e.g. "take her to a hospital immediately" or "no need to visit, watch at home" — use that, with `label_basis: vet_answer`.
  - Otherwise apply §2–§4, with `label_basis: guide`. This covers answers with no urgency, answers with only general advice, and only "call your vet"-type wording.
- **Machine translation.** The English text is GPT-4o-mini's translation of Korean posts. Do not edit the text.
- **`mt_puppy`.** Add this flag when the question says "puppy" but the stated age (or context) is clearly an adult dog. Do not apply the puppy modifier in that case. Results for this group are reported separately.
- **Treatment in progress / already diagnosed.** Label the current situation described. If no current problem is described, discard.
- **Discard** cats, questions that are not about a sign or symptom (e.g. breed, food brand, training, costs), and questions that are pure veterinary knowledge.

## 6. RVC: derived vet time frame → label

**Derivation (not published by the authors).** The paper reports that urgency was decided by majority vote of 14 UK veterinary surgeons (ties → the more urgent option). It does not publish a per-vignette result. In the open dataset, each owner response has a `2.SCORE` column comparing the owner's answer with the vets' consensus ("Same urgency assessment" / "More urgent" / "Less urgent"). The owner option scored "Same" is therefore the vets' consensus.

`eval/rvc.py` accepts a vignette only if exactly one option is scored "Same" and every "More" or "Less" response falls on the correct side of it; otherwise it raises an error. All 30 vignettes pass. The value is stored as `vet_timeframe_derived`. Vote counts are not available.

| RVC option (verbatim) | `vet_timeframe_derived` | Label | Vignettes |
|---|---|---|---|
| seek veterinary advice and care immediately (within an hour) | `within_1h` | red | 5 |
| … within 12 hours | `within_12h` | yellow | 10 |
| … within 24 hours | `within_24h` | yellow | 6 |
| … within a week (7 days) | `within_7d` | green | 9 |
| … within a fortnight (two weeks – 14 days) | `within_14d` | green | 0 |
| self-care (don't seek veterinary advice and care immediately…) | `self_care` | green | 0 |

The original time frame is kept on every case. Besides red under-triage, the eval reports **how many `within_12h` cases were predicted green**.

## 7. Flags and reporting

| Flag | Meaning |
|---|---|
| `borderline` | The rule that fired is marked `borderline` in §1.1 or §3, or the case sits on a threshold |
| `insufficient_info` | §4 applied |
| `mt_puppy` | PetQA "puppy" that is clearly an adult dog |

Headline metrics are reported twice: **including** and **excluding** `borderline` and `insufficient_info` cases. Synthetic, RVC and PetQA are always reported separately.

## Sources

All sources were fetched and read on 2026-12-28. "KB" means the page is also indexed in the system's own retrieval knowledge base (`modules/config.py`).

| Key | Page | KB |
|---|---|---|
| [Cornell-ER] | [Cornell Riney Canine Health Center — When to go to the ER (Jun 2025)](https://riney.vet.cornell.edu/member-benefits-health-tips/when-to-go-to-the-er-june-2025) | no |
| [Merck-EC] | [Merck Veterinary Manual (pet owner) — What to Do in a Dog or Cat Emergency](https://www.merckvetmanual.com/special-pet-topics/emergencies/emergency-care-for-dogs-and-cats) | no |
| [PetMD-10] | [PetMD — 10 Signs You Need to See a Veterinarian](https://www.petmd.com/dog/general-health/signs-you-need-see-a-veterinarian) | no |
| [AKC-Call] | [AKC (Dr. Jerry Klein) — When Should I Call the Vet?](https://www.akc.org/expert-advice/health/should-i-call-my-dogs-vet/) | no |
| [PDSA-RS] | [PDSA — Reverse Sneezing in Dogs](https://www.pdsa.org.uk/pet-help-and-advice/pet-health-hub/conditions/reverse-sneezing-in-dogs) | no |
| [PetMD-Pant] | [PetMD — Why Do Dogs Pant?](https://www.petmd.com/dog/general-health/why-do-dogs-pant) | no |
| [PetMD-Grass] | [PetMD — Why Do Dogs Eat Grass?](https://www.petmd.com/dog/behavior/why-do-dogs-eat-grass) | no |
| [BondVet-Vomit] | [Bond Vet — Why Is My Dog Vomiting?](https://bondvet.com/blog/why-is-my-dog-throwing-up) | yes |
| [PetMD-Diarrhea] | [PetMD — Dog Diarrhea](https://www.petmd.com/dog/symptoms/dog-diarrhea) | yes |
| [PetMD-Limp] | [PetMD — Why Is My Dog Limping?](https://www.petmd.com/dog/symptoms/why-is-my-dog-limping) | yes |
| [PetMD-Leth] | [PetMD — Lethargy in Dogs: When To Worry](https://www.petmd.com/dog/symptoms/lethargy-in-dogs) | yes |
| RVC | Farrow M, O'Neill DG, Packer RMA (2026). *To see or not to see the vet: A vignette-based study of decision-making by UK dog owners regarding seeking veterinary care for commonly presenting conditions.* PLoS ONE 21(1): e0339723. [doi:10.1371/journal.pone.0339723](https://doi.org/10.1371/journal.pone.0339723). Data: [doi:10.6084/m9.figshare.30884855](https://doi.org/10.6084/m9.figshare.30884855) | no |
| PetQA | Kim et al. (2026). *PetQA: Benchmarking Veterinary Knowledge and Clinical Reasoning.* EMNLP 2026. [paper](https://aclanthology.org/2026.emnlp-main.2522/), [data](https://huggingface.co/datasets/humane-lab/PetQA) (CC BY-NC-ND 4.0) | no |

Not used: AVMA "Animal emergencies" (page was empty), AAHA "Is this a pet emergency?" (403), BluePearl (403), and VCA "Emergencies in Dogs" (only partly verbatim-verified).
