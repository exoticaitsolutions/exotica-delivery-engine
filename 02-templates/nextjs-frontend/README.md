# Exotica Next.js Frontend Template

Production-ready Next.js 14 + TypeScript + Tailwind scaffold.

## Stack

- **Next.js** 14 (App Router)
- **TypeScript** strict mode
- **Tailwind CSS** 3.4
- **Docker** multi-stage build with standalone output

## Quickstart

```bash
cp .env.example .env.local
docker-compose up
```

App: http://localhost:3000

## Local Dev (without Docker)

```bash
npm install
npm run dev
```

## Project Structure

```
src/
  app/
    layout.tsx     — Root layout, fonts, metadata
    page.tsx       — Home page
    globals.css    — Tailwind directives
  components/
    ui/
      Button.tsx   — Reusable button component
  lib/
    api.ts         — Fetch wrapper for backend calls
    utils.ts       — cn() and other utilities
```

## Add a New Page

Create `src/app/your-page/page.tsx` — Next.js App Router handles routing automatically.

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `NEXT_PUBLIC_API_URL` | Backend API base URL | `http://localhost:8000` |
