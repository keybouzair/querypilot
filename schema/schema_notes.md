# QueryPilot schema notes

All monetary columns are Indian rupees (INR). **Revenue** means `SUM(transactions.amount_inr)` for transactions with `status = 'SUCCESS'`; refunds are not deducted unless a question explicitly asks for net revenue.

| Table | Purpose | Important fields |
|---|---|---|
| `regions` | Merchant/customer geography | `state`, `city`, `zone` (North, South, East, West, Central) |
| `customers` | Synthetic account attributes | `age_group`, `segment`, `signup_date`, `region_id` |
| `merchants` | Merchants accepting payments | `name`, `category`, `region_id`, `onboarded_date` |
| `transactions` | One payment attempt | `txn_date`, `amount_inr`, `payment_method`, `status`, `failure_reason` |
| `refunds` | Refunds linked to a transaction | `refund_date`, `amount_inr` |

Use `date(txn_date)` for day-level SQLite groupings and `strftime('%Y-%m', txn_date)` for month groupings. For Postgres, use `DATE(txn_date)` and `TO_CHAR(txn_date, 'YYYY-MM')`.
