# Model provenance

`SN74LVC04A.cir` is TI's unmodified behavioural model, revision 2.0,
downloaded on 2026-11-28 from [TI SCAM116](https://www.ti.com/lit/zip/scam116),
linked by the [SN74LVC04A page](https://www.ti.com/product/SN74LVC04A).
Its header describes typical 25 °C behaviour. It does not establish process
or temperature limits. TI's copyright and disclaimer remain intact.

`discrete.lib` uses the **BC817-25 model tagged NXP** in the installed
LTspice `standard.bjt`, accessed 2026-11-28. The transistor is renamed
`NPN_GENERIC`; descriptive rating/manufacturer fields were removed.
It is identical to `candidates/BC817-25.lib`. This historical family model
does not qualify a current manufacturer's exact order code or production lot.
The schematic specifies BC817-25 in SOT-23; arbitrary BC817 substitutions
are not supported by the timing results.

The other comparison libraries came from that same installed BJT library:

| Library | Original model tag | Scope |
| --- | --- | --- |
| BC817-25 | NXP | Selected family-model estimate |
| BC817-40 | NXP | Alternative grade comparison |
| BC817-16 | Rohm | Different manufacturer and grade, not a Nexperia corner |
| BC546B | NXP | Through-hole part, excluded from selection |
| 2N2369 | NXP | Family estimate only; not an exact MMBT2369A model |
| `generic_3904.lib` | NXP 2N3904 | Archived earlier exploratory model |

Every discrete library also contains the BAT54 model tagged Vishay in
LTspice `standard.dio`. This is a family model, not exact BAT54WS qualification.
No exact usable transient model was found for PNT523T503E0-2 or LMBT3904TT1G.
Their absence is not evidence that those parts are too slow.

The runner retains generated models and decks in `build/spice/<case>/`.
Only explicit sensitivity cases change the TI model's 3.3 V switching
threshold to 0.8 or 2.0 V; these are experiments, not vendor corners.
Transistor BF overrides and an offset source explore pair mismatch.

The reference is an **ideal 1.47684 V source**, with ±20 mV sensitivity cases.
The substitution comparison explicitly retains the previous 1.45576 V
reference and previous resistors; its selected-part cases use the new values.
TLV431 startup, regulation, shared-reference interaction and actual layout
are not modelled. Added collector/reference-base capacitances are assumed
2 pF / 1 pF parasitics, and 15 pF is the external output load. These are not
fitted schematic capacitors. DS8640's fan-out-of-ten DC load is not included.

`results/provenance.json` records simulator identification and default model
hashes. `results/transistor_comparison.json` records each candidate model hash.
