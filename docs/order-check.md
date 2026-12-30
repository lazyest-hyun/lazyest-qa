# When the total hides four bad orders

[한국어](order-check.ko.md) · [Python example](../examples/order_check.py) · [Regression tests](../tests/test_order_example.py)

A shop records one payment per order and allows several partial refunds. Its closing statement should list **every paid order exactly once**, with the balance left after all refunds. The amounts are integer KRW. In this fictional exercise the event log is the reference.

## Predict the result

B-101 had one payment of 28,000 and two refunds of 3,000 and 5,000. The other four payments had no refunds. The total of the seven events is 95,000. So is the initial statement. Which rows need review?

| Order | Events after refunds | Initial statement | Corrected statement |
| --- | ---: | ---: | ---: |
| B-101 | 20,000 | 20,000 | 20,000 |
| B-102 | 18,000 | 17,000 | 18,000 |
| B-103 | 22,000 | 23,000 | 22,000 |
| B-104 | 10,000 | missing | 10,000 |
| B-105 | 25,000 | 25,000 | 25,000 |
| B-999 | missing | 10,000 | missing |
| **Total** | **95,000** | **95,000** | **95,000** |

<details>
<summary>Check your reasoning</summary>

**B-102 and B-103** differ by opposite amounts of 1,000. They cancel when summed. **B-104 and B-999** each show 10,000 on just one side. A check that compares sorted amounts also misses this change of ID.

Compare the union of the order IDs, then check both presence and amount. A fully refunded order should still be present with a zero balance. One regression test moves a zero between two IDs to make sure missing and zero stay distinct.

</details>

## Run a check

From the repository root, run `python3 examples/order_check.py` with Python 3.9 or later. The three checks use only the data in that file. The final line reports whether the exercise reproduced all three expected verdicts, including the intentional failure.

| Single check | Expected verdict | Exit code | Evidence |
| --- | --- | ---: | --- |
| `python3 examples/order_check.py --case total` | PASS | 0 | Individual orders unchecked |
| `python3 examples/order_check.py --case orders` | FAIL | 1 | Four rows to review |
| `python3 examples/order_check.py --case corrected` | PASS | 0 | Five orders agree |

Add `--json` to see individual balances. An unchecked list of differences is `null`. A completed check with no differences returns `[]`. In a row, `null` means the ID is missing on that side.

For a visual replay, open [the Korean order comparison](https://lazyest.com/order-balance). Switch `가상 자료` from `합계가 같은 날` to `수정한 대조표`. The review count goes from four to zero with no change in the total. You can download the three example CSV files on the page. The script works independently of the website.

## Try a QA task

With Lazyest-qa available, use the following request in a checkout of this repository.

> Run the three single checks in docs/order-check.md. Before running them, state the expected verdicts. Keep the first failure. Explain which errors the total misses, then distinguish confirmation on corrected data from regression coverage. Use only the supplied examples. Leave the code unchanged.

To practice regression testing, run `python3 -m unittest discover -s tests -p 'test_order_example.py' -v`. Compare your evidence with the [report template](../plugins/lazyest-qa/skills/lazyest-qa/assets/test-report.md).

The corrected input demonstrates what a matching statement looks like. The checker itself stays fixed. This exercise assumes valid events and unique statement keys. It covers neither raw CSV parsing nor fees, bank deposits or actual customer records.
