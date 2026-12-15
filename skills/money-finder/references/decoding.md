# Working out a strange billing name

Work in this order. Stop when you're sure.

## 1. Read the star

Most odd names are `BILLING COMPANY * REAL SELLER`. What's before the star took the money. What's after it is who you bought from.

| Starts with | What it means | Where to look it up |
|---|---|---|
| `PADDLE.NET*` | Paddle sells software for other companies | The product follows the star. paddle.net looks up a charge |
| `FS *` or `FSPRG` | FastSpring, same idea | fastspring.com has a charge lookup page |
| `DRI*` | Digital River, software. Often antivirus | The software maker's site |
| `2CO.COM*` | 2Checkout, software | The order email |
| `PAYPAL *` or `PP*` | Paid through PayPal | PayPal: Settings, Payments, Automatic payments |
| `SQ *` | A shop using Square | The shop name follows |
| `TST*` | A restaurant using Toast | The restaurant name follows |
| `SP ` | A store running on Shopify | The store name follows |
| `IN *` | A company that invoiced you with QuickBooks. Not QuickBooks itself | Search your email for the invoice |
| `ABC*` | ABC, a billing company many gyms use | The gym's name follows |
| `SQSP*` | Squarespace | Squarespace account, Billing |
| `DNH*` | GoDaddy | GoDaddy account, Renewals |
| `APPLE.COM/BILL` | Anything bought through Apple. They never say which | iPhone: Settings, your name, Subscriptions. Match the price |
| `GOOGLE *` | Anything bought through Google. The maker follows the star | payments.google.com |
| `MSBILL.INFO` | Microsoft | account.microsoft.com/services |

## 2. Read the rest of the line

- A phone number is usually the seller's support line. It's the fastest way to find out.
- A two letter code at the end is a state or a country. `CY`, `IE`, `NL` and `LU` are countries a lot of online software bills from. That's why a small foreign fee sometimes sits next to it.
- A web address in the line beats the name in front of it.

## 3. Use what's around it

- Same amount, same day each month: a subscription.
- A dollar or so, then a bigger charge within 40 days: a trial.
- Once a year, near the same date: a renewal. Web addresses, antivirus, memberships and insurance do this.
- Started the same week as something else they bought: often an add-on.

## 4. Search the person's email

If an email tool is connected, search for the exact amount with the cents ("24.95"), then the date. Receipts nearly always show the amount, even when the name is different. This is the trick that solves most of them.

## 5. Still stuck

Say "I don't know what this is." Give them the phone number from the line and this script:

> "Hi, I have a charge from you for [amount] on [date]. What is it for, what email is it under, and how do I cancel it?"

If nobody can tell them, the bank can. They can also ask the bank to block that seller.

## Saving what you learn

Add it to `answers.csv` for this person, or to `decoder.csv` if it's true for everyone. In `decoder.csv`:

- `pattern` is matched against the line in capital letters. The first row that matches wins, so put narrow ones above wide ones.
- `one_company` is `y` when the name is one brand. Leave it blank for a type of place, like "Coffee and snacks".
- `kind` is one of: `sub`, `bill` (fixed), `variable` (moves every month), `shop`, `habit` (coffee, fuel, parking, where repeats are normal), `ticket`, `person`, `check`, `atm`, `transfer`, `cardpay`, `deposit`, `fee`, `interest`, `tax`.
- `job` is what it does, in two words. Two live subscriptions with the same job set off check 6.

## Category names that count as must-pay

Use these exact names when you add an answer or a decoder row, or the "how long could you go" number comes out wrong: Rent and space, Loans and leases, Insurance, Utilities, Phone and internet, Groceries, Fuel, Taxes and licenses. A truck or equipment loan goes under Loans and leases.
