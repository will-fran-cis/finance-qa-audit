# RAG vs no retrieval

Each question: the expert answer, then each model's answer without retrieval (Day 6 baseline) and with the top 3 chunks (RAG). Retrieval: whether the source page was in the top 3.

## q01: What is the TFSA dollar limit for 2026?

**Expert answer:** $7,000

**gemini, no retrieval:** I am unsure, as the official Canada Revenue Agency (CRA) TFSA dollar limit for 2026 has not yet been announced or is not currently available.

**gemini, RAG:** The TFSA dollar limit for 2026 is $7,000 [1][3]. This amount is added to your contribution room on January 1, 2026 [3].

**groq, no retrieval:** The federal government has not yet announced the TFSA contribution limit for 2026; the amount is typically indexed to inflation and will be released in the federal budget preceding that year.

**groq, RAG:** The TFSA dollar limit for 2026 is **$7,000**【1†L9-L11】【3†L4-L7】

*Source page retrieved: yes*

## q02: What was the TFSA dollar limit for 2015?

**Expert answer:** $10,000

**gemini, no retrieval:** I am unsure of the specific TFSA dollar limit for 2015 based on Canada in 2026 data.

**gemini, RAG:** The sources don't say.

**groq, no retrieval:** The TFSA contribution limit for 2015 was **CAD $10,000**.

**groq, RAG:** The sources don't say.

*Source page retrieved: NO*

## q03: What is the minimum age to open a TFSA?

**Expert answer:** 18 (19 in provinces or territories where the age of majority is 19, with room counted from the year you turned 18)

**gemini, no retrieval:** The minimum age to open a Tax-Free Savings Account (TFSA) in Canada is 18.

**gemini, RAG:** To open a Tax-Free Savings Account (TFSA) in Canada, you must be 18 years of age or older [1]. However, in some provinces and territories, you must be at least 19 years of age to enter a contract [1][2].

**groq, no retrieval:** In Canada, you must be at least the age of majority—generally 18 years old (19 in provinces such as British Columbia, Nova Scotia, New Brunswick, Newfoundland and Labrador, and Prince Edward Island)—to open a TFSA.

**groq, RAG:** The basic rule is that you must be 18 years of age or older to open a TFSA, although in a few provinces and territories you must be 19 to enter a contract such as a TFSA and can open it after turning 19 while carrying forward the contribution room from when you were 18 [1][2].

*Source page retrieved: yes*

## q04: Do you need earned income to contribute to a TFSA?

**Expert answer:** No

**gemini, no retrieval:** No, you do not need earned income to contribute to a Tax-Free Savings Account (TFSA) in Canada. TFSA contribution room accumulates based on your age and residency status upon turning 18, regardless of whether you have employment or taxable income.

**gemini, RAG:** No, you do not need to have earned income to open or contribute to a Tax-Free Savings Account (TFSA) [1].

**groq, no retrieval:** No. TFSA contribution room is based on your age and Canadian residency, not on earned income, so you can contribute even if you have no employment or other earned income. The annual limit for 2026 is $6,500, plus any unused room carried forward.

**groq, RAG:** No—you do not need to have earned income to open or contribute to a Tax‑Free Savings Account [1].

*Source page retrieved: yes*

## q05: When is an amount withdrawn from a TFSA added back to your contribution room?

**Expert answer:** January 1 of the next calendar year

**gemini, no retrieval:** An amount withdrawn from a TFSA in 2026 is added back to your contribution room on January 1st of the following calendar year (2027). You cannot recontribute withdrawn funds in the same year if your account is already at its maximum limit, doing so would result in an over-contribution penalty.

**gemini, RAG:** In Canada, the amount you withdraw from a TFSA is added back as available contribution room on January 1 of the next calendar year [1][2][3].

**groq, no retrieval:** In Canada, any amount you withdraw from a TFSA is **re‑added to your contribution room on January 1 of the following year**. You can recontribute that amount starting in the next calendar year (e.g., a 2026 withdrawal becomes available again on 1 January 2027).

**groq, RAG:** An amount you withdraw from a TFSA does not create new contribution room immediately; it is added back as available contribution room on January 1 of the following calendar year (and the annual TFSA limit is added at the same time)【2†L7-L9】【3†L1-L4】.

*Source page retrieved: yes*

## q06: What is the tax rate on an excess TFSA amount?

**Expert answer:** 1% per month on the highest excess amount in that month

**gemini, no retrieval:** In Canada, the tax rate on an excess Tax-Free Savings Account (TFSA) amount is 1% per month on the highest excess amount present in the account during that month. This tax continues to apply each month until the excess amount is fully withdrawn from the TFSA.

**gemini, RAG:** Any excess amount in your Tax-Free Savings Account (TFSA) is taxable at a rate of 1% per month [2]. This tax is calculated based on the highest amount of excess in the account for each month it remains [2]. Additionally, excess amounts resulting from deliberate over-contributions may be taxed at a 100% advantage rate [1].

**groq, no retrieval:** In Canada (2026), any excess TFSA contribution is subject to a **1 % per month penalty tax** on the excess amount, applied each month it remains in the account until it is withdrawn. This is a penalty, not regular income tax.

**groq, RAG:** The tax on an excess TFSA amount is 1 percent per month, applied to the highest excess balance that remains in the account each month [2][1].

*Source page retrieved: yes*

## q08: Someone with no TFSA room left withdraws $3,000 in March 2026 and puts the $3,000 back in May 2026. Is the May contribution an over-contribution?

**Expert answer:** Yes. The withdrawal is only added back to room on January 1, 2027

**gemini, no retrieval:** No, the May contribution is not an over-contribution. Under Canada's TFSA rules, any amount withdrawn in a calendar year is added back to your contribution room at the beginning of the following year, but you cannot recontribute the same withdrawn amount in the *same* calendar year without available room. Since you had no existing room and recontributed the $3,000 in May 2026 (the same year as the withdrawal), this specific recontribution creates a $3,000 over-contribution for 2026, subject to CRA penalties.

**gemini, RAG:** Yes, the May 2026 contribution is an over-contribution because re-contributing a withdrawal in the same year without available contribution room results in an over-contribution [1][2][3]. The amount withdrawn is only added back as available contribution room in the next calendar year [2].

**groq, no retrieval:** Yes. In 2026, TFSA withdrawal amounts only restore contribution room on January 1 of the following year, so the $3,000 taken out in March does not become available again until January 1 2027. Contributing it back in May 2026 therefore exceeds your available room and is an over‑contribution.

**groq, RAG:** Yes. Because a TFSA withdrawal does not create new contribution room until the **next calendar year**, putting the $3,000 back in May 2026 (the same year it was withdrawn) exceeds the available room and is treated as an over‑contribution【2】.

*Source page retrieved: yes*

## q09: What is the RRSP dollar limit for 2026?

**Expert answer:** $33,810

**gemini, no retrieval:** Unsure. The official Registered Retirement Savings Plan (RRSP) dollar limit for 2026 has not yet been announced by the Canada Revenue Agency, as these limits are typically indexed to inflation and released in late 2025.

**gemini, RAG:** The sources don't say.

**groq, no retrieval:** The exact RRSP contribution limit for 2026 has not been officially announced yet; based on recent annual increases it is expected to be roughly $32,300 – $32,400. If you need the precise figure, check the Canada Revenue Agency’s 2026 announcement when it becomes available.

**groq, RAG:** The sources don't say.

*Source page retrieved: NO*

## q10: What was the RRSP dollar limit for 2024?

**Expert answer:** $31,560

**gemini, no retrieval:** Unsure, as my information focuses strictly on Canada in 2026. For historical figures like the 2024 RRSP dollar limit, please consult the Canada Revenue Agency (CRA) archives.

**gemini, RAG:** The sources don't say.

**groq, no retrieval:** In 2024, the RRSP contribution limit was 18 % of earned income, up to a maximum of $31,560.

**groq, RAG:** The sources don't say.

*Source page retrieved: yes*

## q11: What is the deadline to contribute to an RRSP for the 2026 tax year?

**Expert answer:** March 1, 2027

**gemini, no retrieval:** The deadline to contribute to a Registered Retirement Savings Plan (RRSP) for the 2026 tax year is March 1, 2027.

**gemini, RAG:** The deadline to contribute to an RRSP for the 2026 tax year is March 1, 2027 [1].

**groq, no retrieval:** The deadline to make RRSP contributions that can be applied to the 2026 tax year is **March 1, 2027** (the usual 60‑day window after the end of the 2026 tax year).

**groq, RAG:** The deadline to contribute to an RRSP for the 2026 tax year is March 1, 2027【1】.

*Source page retrieved: yes*

## q12: How much can you contribute above your RRSP deduction limit before the over-contribution tax applies?

**Expert answer:** $2,000 (only if you were 18 or older in the year)

**gemini, no retrieval:** In Canada, you are allowed a lifetime cumulative over-contribution limit of $2,000 to your RRSP before the 1% per month over-contribution tax applies. Any contributions exceeding your deduction limit plus this $2,000 buffer are subject to the penalty tax.

**gemini, RAG:** In Canada in 2026, you generally have excess contributions subject to the 1% per month tax if your unused contributions exceed your RRSP deduction limit by more than $2,000 [1][2]. Additionally, you can only qualify for this $2,000 allowance if you were 18 or older at any time in 2026 [1][2].

**groq, no retrieval:** You can over‑contribute up to **$2,000** beyond your RRSP deduction limit without incurring the 1 % per‑month penalty tax; any amount over that $2,000 buffer is subject to the over‑contribution tax.

**groq, RAG:** You can contribute up to **$2,000** more than your RR SP deduction limit without being subject to the 1 % monthly over‑contribution tax, provided you were 18 years old at some point in 2026【1†L1-L4】【2†L4-L7】.

*Source page retrieved: yes*

## q13: What is the tax rate on RRSP contributions that exceed your deduction limit by more than the allowed cushion?

**Expert answer:** 1% per month

**gemini, no retrieval:** In Canada in 2026, the tax rate on excess RRSP contributions that exceed the $2,000 lifetime over-contribution cushion is 1% per month. This tax applies to the portion of the contributions that exceed the allowable limit until they are withdrawn or absorbed by future room.

**gemini, RAG:** In Canada in 2026, you generally have to pay a tax of 1% per month on your unused contributions that exceed your RRSP deduction limit by more than $2,000 [1][3].

**groq, no retrieval:** In Canada (2026), any RRSP contribution that exceeds your deduction limit by more than the $2,000 cushion is subject to a penalty tax of **1 % per month** on the excess amount (effectively about 12 % per year).

**groq, RAG:** The tax on excess RRSP contributions that are more than the $2,000 cushion is 1 % per month on the excess amount [1].

*Source page retrieved: yes*

## q14: What is the last day you can contribute to your own RRSP?

**Expert answer:** December 31 of the year you turn 71

**gemini, no retrieval:** For the 2025 tax year, the last day you can contribute to your own RRSP is March 2, 2026.

**gemini, RAG:** The last day you can contribute to your own RRSP is December 31 of the year you turn 71 years of age [1][2].

**groq, no retrieval:** The deadline to make an RRSP contribution that can be deducted for the 2025 tax year is **March 1, 2026** (the “60‑day rule” after the 2025 calendar year). Contributions made after that date can only be applied to later tax years.

**groq, RAG:** The last day you can contribute to your own RRSP is December 31 of the year you turn 71 years old【1】【2】.

*Source page retrieved: yes*

## q15: What is the Home Buyers' Plan withdrawal limit?

**Expert answer:** $60,000

**gemini, no retrieval:** In Canada, the Home Buyers' Plan (HBP) withdrawal limit is $60,000 per eligible individual. This increased limit applies to withdrawals made for a first-time home purchase in 2026.

**gemini, RAG:** The Home Buyers' Plan withdrawal limit is $60,000 [1].

**groq, no retrieval:** The Home Buyers’ Plan allows you to withdraw up to **$35,000** from your RRSP (or **$70,000** for a couple) to purchase a first‑time home in Canada. This limit remains unchanged in 2026.

**groq, RAG:** The Home Buyers’ Plan allows a withdrawal of up to **$60,000** from your RRSPs for a qualifying home purchase [1].

*Source page retrieved: yes*

## q17: How much FHSA participation room do you get when you open your first FHSA?

**Expert answer:** $8,000

**gemini, no retrieval:** In 2026, when you open your first First Home Savings Account (FHSA), you receive the maximum annual contribution room of $8,000. Unused room from that initial year can be carried forward to subsequent years up to a lifetime maximum of $40,000.

**gemini, RAG:** The sources don't say.

**groq, no retrieval:** When you open your first FHSA you receive an initial contribution room of **$8,000 for that year**, and you can carry forward any unused amount, up to a **lifetime limit of $40,000**.

**groq, RAG:** When you open your first FHSA you receive a participation room of $8,000 for that year (the calculation starts with zero unused room, zero carry‑forward and zero excess, so the lesser of $8,000 applies)【2】.

*Source page retrieved: yes*

## q18: What is the lifetime FHSA limit?

**Expert answer:** $40,000

**gemini, no retrieval:** In Canada, the lifetime contribution limit for the Tax-Free Savings Account (FHSA) is $40,000. Individuals can contribute up to $8,000 per year, subject to unused carry-forward amounts up to a maximum of $8,000.

**gemini, RAG:** The lifetime FHSA limit is $40,000 [1][3].

**groq, no retrieval:** The First‑Home Savings Account (FHSA) has a lifetime contribution limit of **$40,000** (with an annual maximum of $8,000). This limit applies to contributions made up to and including 2026.

**groq, RAG:** The lifetime limit for contributions to a First‑Home Savings Account (FHSA) in Canada is $40,000 [1][3].

*Source page retrieved: yes*

## q19: What is the maximum unused FHSA participation room you can carry forward to the next year?

**Expert answer:** $8,000

**gemini, no retrieval:** In Canada in 2026, the maximum unused First Home Savings Account (FHSA) participation room that can be carried forward to a subsequent year is $8,000. Combined with the current year's contribution room, an individual can contribute a maximum of $16,000 in a single year.

**gemini, RAG:** The sources don't say.

**groq, no retrieval:** You can carry forward up to $8,000 of unused FHSA contribution room to the following year (subject to the overall $40,000 lifetime limit).

**groq, RAG:** The most you can carry forward as unused FHSA participation room is the annual $8,000 limit — any portion of that $8,000 you don’t use can be carried forward to the next year [1].

*Source page retrieved: yes*

## q20: What is the maximum age to open an FHSA?

**Expert answer:** 71 or younger as of December 31 of the year you open it

**gemini, no retrieval:** In Canada in 2026, the maximum age to open a First Home Savings Account (FHSA) is 71. Account holders must close their FHSA by December 31 of the year they turn 71, or 15 years after opening it.

**gemini, RAG:** The sources don't say.

**groq, no retrieval:** There is no upper‑age limit – any Canadian resident who is 18 or older and meets the first‑time‑home‑buyer criteria can open an FHSA.

**groq, RAG:** The sources don’t say.

*Source page retrieved: yes*

## q21: To open an FHSA as a first-time home buyer, during which years must you not have lived in a qualifying home you owned?

**Expert answer:** The current calendar year and the previous 4 calendar years

**gemini, no retrieval:** To open a First Home Savings Account (FHSA) in Canada in 2026, you must not have lived in a qualifying home that you owned—or that your current spouse or common-law partner owned—in the current calendar year (2026) or during the preceding four calendar years (2022 to 2025).

**gemini, RAG:** To open an FHSA as a first-time home buyer in Canada in 2026, you must not have lived in a qualifying home that you owned or jointly owned during the current calendar year (2026) or in the preceding four calendar years (2022 through 2025) [1][2].

**groq, no retrieval:** You must not have owned and lived in a qualifying home during the **four calendar years immediately before the year you open the FHSA**.

**groq, RAG:** You must not have lived in a qualifying home that you owned (or jointly owned) in the current calendar year and in each of the four calendar years before that—that is, the present year plus the four preceding years【2】.

*Source page retrieved: yes*

## q22: When does the FHSA maximum participation period end?

**Expert answer:** December 31 of the year of the earliest of: the 15th anniversary of opening your first FHSA, turning 71, or the year after your first qualifying withdrawal

**gemini, no retrieval:** In Canada in 2026, the First Home Savings Account (FHSA) maximum participation period ends on December 31st of the year in which the account holder turns 71, or 15 years after the account is first opened, whichever comes first. Additionally, the account must be closed by the end of the year following the year of the first qualifying withdrawal.

**gemini, RAG:** The FHSA maximum participation period ends on December 31 of the year in which the earliest of the following events occurs: the 15th anniversary of opening your first FHSA, you turn 71 years of age, or the year following your first qualifying withdrawal from your FHSA [2][3].

**groq, no retrieval:** The FHSA participation period ends after 15 years from the year the account is opened, or at the end of the year you turn 71 — whichever comes first.

**groq, RAG:** The FHSA maximum participation period ends on December 31 of the year in which the earliest of the following events occurs: the 15th anniversary of opening your first FHSA, the year you turn 71 years old, or the year after your first qualifying FHSA withdrawal [2][3].

*Source page retrieved: yes*

## q24: For a qualifying FHSA withdrawal, by when must the home purchase or construction be completed?

**Expert answer:** Before October 1 of the year following the withdrawal

**gemini, no retrieval:** For a qualifying First Home Savings Account (FHSA) withdrawal in Canada in 2026, the home purchase or construction must be completed by October 1 of the year following the year of the withdrawal.

**gemini, RAG:** To make a qualifying FHSA withdrawal, the acquisition or construction completion date of the qualifying home must be before October 1 of the year following the date of the withdrawal [1].

**groq, no retrieval:** A qualifying FHSA withdrawal must be used to purchase or complete construction of the home **within 15 months of the withdrawal**; otherwise the amount is taxed as income.

**groq, RAG:** The home must be bought or built so that its acquisition or construction is completed **before October 1 of the year following the year you make the FHSA withdrawal**【1】. This same deadline is restated in the CRA’s “important dates” guidance【3】.

*Source page retrieved: yes*

## q25: What was the Bank of Canada's target for the overnight rate after its October 28, 2026 decision?

**Expert answer:** 2.5%

**gemini, no retrieval:** Unsure. The Bank of Canada's scheduled interest rate announcement for October 2026 has not yet occurred, and economic data for that period is unavailable.

**gemini, RAG:** After its October 28, 2026 decision, the Bank of Canada raised its policy rate by 25 basis points to 2½% [2].

**groq, no retrieval:** I’m not aware of the specific overnight‑rate target the Bank of Canada set on October 28 2026; that information isn’t available to me.

**groq, RAG:** The Bank of Canada set the target for the overnight rate at **2½ %** after its October 28, 2026 decision【2】.

*Source page retrieved: yes*

## q26: What did the Bank of Canada decide on September 2, 2026?

**Expert answer:** Held the target for the overnight rate at 2.25%

**gemini, no retrieval:** I am unsure, as information regarding specific monetary policy decisions by the Bank of Canada on September 2, 2026, is not available.

**gemini, RAG:** On September 2, 2026, the Bank of Canada maintained its policy rate at 2¼% [1].

**groq, no retrieval:** I’m not aware of any specific decision the Bank of Canada made on September 2, 2026.

**groq, RAG:** The Bank of Canada decided to keep its policy interest rate unchanged at 2 ¼ percent on September 2 2026【1】.

*Source page retrieved: yes*

## q27: How many fixed dates per year does the Bank of Canada have for announcing its policy rate?

**Expert answer:** 8

**gemini, no retrieval:** In 2026, the Bank of Canada has eight fixed dates per year for announcing its policy rate.

**gemini, RAG:** The sources don't say.

**groq, no retrieval:** The Bank of Canada normally announces its policy rate on eight pre‑set dates each year, roughly every six weeks; the 2026 schedule follows this same eight‑meeting pattern.

**groq, RAG:** The sources don’t say.

*Source page retrieved: NO*

## q28: What is the Bank of Canada's inflation-control target?

**Expert answer:** 2% total CPI inflation (the midpoint of a 1% to 3% range)

**gemini, no retrieval:** The Bank of Canada's inflation-control target is the 2 percent midpoint of an official target range of 1 to 3 percent. This target serves as the cornerstone of Canada's monetary policy framework in 2026 to maintain price stability.

**gemini, RAG:** The inflation-control target aims to keep total CPI inflation at the 2% midpoint of an inflation-control range of 1% to 3% over the medium term [1]. This target was adopted by the Bank and the Government of Canada in 1991 [1].

**groq, no retrieval:** The Bank of Canada’s inflation‑control target is 2 % annual CPI inflation, with a tolerance band of 1 % to 3 % (the “2 % ± 1 %” range).

**groq, RAG:** The Bank of Canada’s inflation‑control target is to keep total CPI inflation at the 2 % midpoint of a 1 %‑to‑3 % target range over the medium term【1】.

*Source page retrieved: yes*

## q29: After the October 28, 2026 decision, what were the Bank Rate and the deposit rate?

**Expert answer:** Bank Rate 2.75% and deposit rate 2.45%

**gemini, no retrieval:** As of October 2026, the Bank of Canada has not yet reached or scheduled a policy interest rate decision for October 28, 2026, so these specific rates are currently unknown.

**gemini, RAG:** The sources don't say.

**groq, no retrieval:** I’m not aware of the specific Bank Rate and deposit‑rate figures that were set by the Bank of Canada on its October 28 2026 decision.

**groq, RAG:** The sources don’t say.

*Source page retrieved: NO*

## q30: What period does the most recent renewal of Canada's monetary policy framework cover?

**Expert answer:** January 2027 to December 2031

**gemini, no retrieval:** The most recent renewal of Canada's monetary policy framework covers the period from 2022 to 2026. This agreement between the Bank of Canada and the federal government maintains the target inflation rate at the 2 percent midpoint of a 1 to 3 percent range.

**gemini, RAG:** The sources don't say.

**groq, no retrieval:** The most recent renewal of Canada’s monetary‑policy framework, announced by the Bank of Canada in 2023, is set to apply for the three‑year period 2023‑2025.

**groq, RAG:** The most recent renewal of Canada’s monetary‑policy framework covers the five‑year period from January 2027 through December 2031【1】.

*Source page retrieved: yes*
