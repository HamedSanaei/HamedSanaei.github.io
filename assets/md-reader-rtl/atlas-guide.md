# راهنمای استقرار

برای راه‌اندازی سرویس، فایل `config.json` را باز کنید و مقدار `PORT=8080` را بررسی کنید.

## جریان درخواست

```mermaid
flowchart LR
    request["درخواست"] --> api["API"] --> queue["Queue"]
```

## تنظیمات سرویس

| گزینه | مقدار |
| --- | --- |
| `PORT` | 8080 |
| `TIMEOUT` | 30s |

## Success rate

The ratio of successful requests to total requests.

$$
\mathrm{rate} = \frac{n_{\mathrm{successful}}}{n_{\mathrm{total}}}
$$
