---
id: 15
title: Describe a dataset
type: brief
lang: python
week: 3
phase: 1
data: [cdr_provider_a.csv]
skills: [writing, source criticism]
minutes: 25
min_words: 80
---
## Task

A new colleague will work with provider A's call records next week. Write a short description of the dataset for them: **five to eight sentences**, as you would put at the top of an analysis note.

Use what you learned in the past exercises and the [codebook](#/data/cdr_provider_a). Run code in an earlier exercise if you need numbers. Cover at least:

- what the data is and what one row stands for;
- what it covers: which numbers, which period, how many events;
- what it does **not** tell you, and the pitfalls for someone using it for the first time.

When you are done, compare your text with the model answer and go through the checklist.

## Model answer

Provider A's delivery contains the historical traffic data of three requested numbers (`+31609876972`, `+31603296553` and `+31600712569`) from 1 January to 2 June 2026: about 5,400 events in all, of which roughly 3,700 belong to the first number. Each row is one event of a requested number (a call, a text message or a data session), seen from that number's side: the cell and the handset (IMEI) are those of the target, not of the other party.

The data shows contact between numbers, not between people. Who used a phone has to be established separately, from subscriber data and other sources. The cell is the antenna that handled the event, which says something about the area the phone was in, not its exact location. Contacts of the requested numbers appear only when they were in touch with a requested number, so this is not a complete picture of anyone else's contacts. Communication through chat apps shows up only as data sessions, without content or other party.

Practical points: times are local; read the number columns as text, because pandas otherwise turns them into floats; data sessions have a duration but no other party; and when two requested numbers talk to each other, the same event appears twice.

## Checklist

- Says what one row is, and from whose side it is seen
- Gives the numbers, the period and the size of the delivery
- Separates numbers from people
- Says what a cell does and does not tell you about location
- Mentions that only contacts with requested numbers are visible
- Mentions at least one practical pitfall: time zone, numbers read as floats, data sessions, double events
- Avoids conclusions the data cannot support
