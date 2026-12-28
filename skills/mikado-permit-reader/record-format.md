# Record format

One JSON file for each act. All names in English, the title of the project in Romanian as printed. Dates are `YYYY-MM-DD`. Leave out what the paper does not say.

| Field | Meaning |
|---|---|
| `file`, `sha256`, `pages` | source file, the first 12 characters of its hash (in `index.json`), the pages of this act |
| `type` | `certificate`, `approval`, `registration`, `land_register`, `study`, `request` (a signed request that waits for its answer), `application` (the permit application form that goes in), `other` |
| `kind`, `issuer`, `object` | what the paper calls itself, who gave it, the title of the project on it |
| `number`, `date` | number and date of the act, not of the application |
| `design_number` | the project number that the paper quotes, exactly as quoted |
| `application` | `number`, `date` of the request |
| `outcome` | `favourable`, `favourable_with_conditions`, `not_needed`, `refused`, `information` |
| `property` | `land_register`, `topographic` (old number), `area_sqm`, `house_number`, `place` |
| `certificate` | the certificate that this paper quotes: `number`, `date`, exactly as quoted |
| `oar` | the OAR registration that this paper quotes: `number`, `date`, exactly as quoted |
| `validity` | `months` from the date, or `until`, or `text` |
| `limits` | certificate only: `height_regimes` (list), `pot_max` (percent), `cut_max`, `zone`, `boundary`, `forbidden` (list) and other limits |
| `requires` | certificate only: the papers it asks for, as codes |
| `covers` | the codes this paper answers |
| `conditions`, `warnings` | short sentences |
| `handwritten` | names of the fields that were written by hand, for example `["number", "date"]` |
| `unsure` | field name and reason |

Codes: `water`, `sewer`, `water_sewer`, `electricity`, `gas`, `rainwater`, `waste`, `road_prior`, `road`, `traffic_police`, `health`, `veterinary`, `environment`, `culture`, `fire_safety`, `fireworks_sale` (only a permission to sell, not fire safety), `lease`, `owner_consent_notarised`, `certificate` (for the request of the certificate), `neighbours_notarised`, `coowner_notarised`, `owner_declaration`, `topo`, `geo`, `geo_af`, `structural_expertise`, `nzeb`, `verifier`, `oar`, `taxes`. Use the same code in `requires` and `covers`. A `request` does not cover anything yet: it shows that the paper is on its way.

Invented example:

```json
{
 "file": "CU.pdf", "sha256": "0123456789ab", "type": "certificate", "kind": "certificat de urbanism",
 "issuer": "Comuna Exemplu", "number": "12", "date": "2026-03-02", "object": "Construire casă de locuit",
 "property": {"land_register": "50001", "area_sqm": 900, "house_number": "7"},
 "limits": {"height_regimes": ["P", "P+M"], "pot_max": 30, "cut_max": 0.6},
 "validity": {"months": 12}, "requires": ["water", "electricity", "topo", "geo_af", "oar"],
 "handwritten": ["number"]
}
```
