# SunStore AI Agent - Pending Tasks

This document tracks the remaining steps to fully deploy and verify the SunStore AI Customer Service Agent.

## 1. Local Verification (Internal Testing)
- [x] **Frontend Start**: Resolve port conflict for Next.js.
  - Command: `npm run dev -- --port 3002` (Try port 3002 or higher).
- [x] **End-to-End Test**:
  - Open `http://localhost:3002`.
  - Chat with Sunny.
  - Verify "Live Catalog" sidebar fetches data from Firestore (via port 8001).
  - Test a purchase (e.g., "I want to buy the Aviators") and check Firestore for the transaction.


## 2. Infrastructure & Deployment
- [x] **Backend (Vercel + Supabase)**:
  - Configure Supabase DB with `inventory` and `transactions` tables.
  - Add `SUPABASE_URL` and `SUPABASE_KEY` to backend `.env`.
  - Deploy backend: `cd backend` -> `vercel deploy` (Uses `vercel.json` to deploy FastAPI).
- [x] **Frontend (Vercel)**:
  - Requires `vercel` CLI or GitHub integration.
  - Update `API_URL` in `page.tsx` to the new Backend Vercel URL before building.
  - Command: `vercel deploy` (follow prompts).

## 3. Environment Variables
- [ ] Add the following to Vercel Settings / Environment:
  - [x] `OPENROUTER_API_KEY`
  - [x] `SUPABASE_URL`
  - [x] `SUPABASE_KEY`

## 4. Final Polish
- [ ] **Custom Domain**: Map `sunstore.ai` (or similar) to the Vercel deployment.
- [x] **Analytics**: Integrate simple tracking for agent performance and common customer queries.

---
*Note: Firestore is already seeded with initial inventory and transactions.*
