# x402 Endpoint Probe

A free GitHub Action that probes an [x402](https://www.x402.org/) endpoint
**without paying**: it sends one unauthenticated request and asserts the
endpoint answers with a well-formed `402 Payment Required` challenge (a
parseable `PAYMENT-REQUIRED` header or `accepts` array), or asserts a health
route returns `200`. Use it in CI to catch a paid API silently going free,
going down, or shipping a malformed payment challenge.

It never signs or sends a payment, needs no wallet, no API key, and no
dependencies (Python 3 standard library on the runner).

## Usage

Assert a paid route challenges correctly:

```yaml
- uses: manteclaw/x402-endpoint-probe-action@v1
  with:
    url: https://your-api.example.com/paid/endpoint
    expect-status: '402'
    require-payment-challenge: 'true'
```

Assert a health route is up:

```yaml
- uses: manteclaw/x402-endpoint-probe-action@v1
  with:
    url: https://manteclaw-x402.fly.dev/health
    expect-status: '200'
    require-payment-challenge: 'false'
```

## Inputs

| Input | Default | Description |
|---|---|---|
| `url` | *(required)* | Endpoint URL to probe |
| `expect-status` | `402` | Expected HTTP status |
| `require-payment-challenge` | `true` | On 402, require a parseable payment challenge |
| `timeout-seconds` | `15` | Request timeout |

## Outputs

| Output | Description |
|---|---|
| `status` | HTTP status returned (0 on network error) |
| `latency-ms` | Round-trip latency |
| `accepts-count` | Payment options in the 402 challenge |
| `networks` | Comma-separated networks offered |

## Try a live x402 API

This action is maintained alongside the Manteclaw x402 API: 1,100+
pay-per-call endpoints across Base, Solana, XRPL, Cardano, and Polygon, with
signed receipts on settled calls and a free daily sample so agents can test
before paying.

Catalog: https://manteclaw-x402.fly.dev/catalog?src=github-action

## License

MIT
