# Design System & Visual Style (`design.md`)

## 1. Design Principles
1. **Clarity over clutter:** A team board should be scannable in seconds. Keep dense task tables airy with clear visual hierarchy and zero decorative noise.
2. **Status at a glance:** Use consistent semantic colors and subtle icons so blocked, urgent, and overdue work stand out immediately.
3. **Zero-friction flow:** Maximum 2 clicks from landing on the app to editing your team's tasks (`Home` → `Open →` → `Select team`).
4. **Explicit state & feedback:** Because PySpark/Delta writes take 1–3 seconds, always communicate loading, saving, saved, and conflict states clearly via spinners, toasts, and banners.
5. **Safe collaboration:** Conflict resolution panels must clearly separate *Your value* from *Teammate's latest value* so users never guess which button overwrites what.

## 2. Overall Visual Style
- **Aesthetic:** Clean, modern productivity workspace (inspired by Linear / Notion / GitHub Projects) adapted for Streamlit's wide layout.
- **Layout:** `layout="wide"` with a clean left sidebar for navigation (`Domains`, `Team Board`, `History`) and session identity.
- **Card Grid (Home):** 3-column bordered cards (`st.container(border=True)`) with domain icon, title, short description, inline status summary, and a full-width primary action button.
- **Board Workspace:** Top utility bar (Domain heading, `Your team` dropdown, `Refresh`, `← All domains`), followed by a 4-column KPI strip (`To Do`, `In Progress`, `Blocked`, `Done (7d)`), and a full-width task table/editor.
- **Borders & Elevation:** Subtle 1 px borders (`#E2E8F0` light / `#334155` dark) instead of heavy drop shadows; rounded corners (`8px` cards, `6px` buttons/inputs).

## 3. Color Palette

### Core Surfaces & Neutrals
| Token | Light Mode | Dark Mode | Usage |
|---|---|---|---|
| `bg-primary` | `#FFFFFF` | `#0F172A` | Main canvas background |
| `bg-secondary` | `#F8FAFC` | `#1E293B` | Sidebar, cards, KPI containers |
| `border-subtle` | `#E2E8F0` | `#334155` | Card borders, table gridlines, dividers |
| `text-primary` | `#0F172A` | `#F8FAFC` | Headings, task titles, primary values |
| `text-secondary` | `#475569` | `#94A3B8` | Descriptions, captions, timestamps |

### Brand & Interactive Accents
| Token | Hex | Usage |
|---|---|---|
| `brand-primary` | `#2563EB` | Primary buttons (`Open →`, `Save changes`, `Add task`), active links |
| `brand-hover` | `#1D4ED8` | Primary button hover state |
| `brand-soft` | `#EFF6FF` | Active selection highlight, info callouts |

### Semantic Status Colors
| Status | Badge / Accent | Soft Background | Icon |
|---|---|---|---|
| **To Do** | `#64748B` (Slate) | `#F1F5F9` | ⚪ |
| **In Progress** | `#2563EB` (Blue) | `#EFF6FF` | 🔵 |
| **Blocked** | `#DC2626` (Red) | `#FEF2F2` | 🔴 |
| **Done** | `#16A34A` (Green) | `#F0FDF4` | 🟢 |

### Priority Colors
| Priority | Accent | Icon |
|---|---|---|
| **Low** | `#64748B` (Muted Slate) | ▫️ |
| **Medium** | `#D97706` (Amber) | 🔸 |
| **High** | `#EA580C` (Orange) | 🔶 |
| **Critical** | `#B91C1C` (Deep Red) | 🚨 |

### Feedback & Concurrency States
| State | Color | Usage |
|---|---|---|
| **Success** | `#16A34A` | Task added, changes saved, merge succeeded |
| **Warning / Conflict** | `#D97706` | Field-level edit conflict requiring *Keep mine / Keep theirs* |
| **Error** | `#DC2626` | Validation failure, Spark/Delta write failure |

## 4. Typography
- **Font Family:**
  - Primary UI: `"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif` (Streamlit default sans-serif stack).
  - Monospace (IDs, timestamps, version numbers, SQL/table refs): `"JetBrains Mono", "Fira Code", ui-monospace, monospace`.
- **Type Scale:**
  | Element | Size | Weight | Usage |
  |---|---|---|---|
  | Page Title (`st.title`) | `2.0rem` (32 px) | 700 | `✅ Team To-Do`, Domain heading |
  | Section / Card Title (`st.subheader`) | `1.25rem` (20 px) | 600 | Domain card titles, Add Task / Conflict headers |
  | KPI Value (`st.metric`) | `1.75rem` (28 px) | 600 | Board status counts |
  | Body / Table Cell | `0.95rem` (15 px) | 400 | Task titles, descriptions, dropdowns |
  | Caption / Metadata (`st.caption`) | `0.80rem` (13 px) | 400 | Descriptions, UTC timestamps, `updated_by` |

## 5. Component & Spacing Guidelines
- **Grid & Spacing:** Base unit `8px`; card padding `16px`; vertical section gap `16–24px`.
- **Table Column Proportions:**
  - `Task` (medium), `Description` (large), `Assignee` / `Status` / `Priority` / `Due` (compact fixed widths), `Last updated by` & `Updated (UTC)` (muted, read-only).
- **Empty States:** Always show a helpful prompt (e.g., `"Select your team to see its to-do list."` or `"No tasks yet for this team — add one above."`) rather than a blank table.
- **Streamlit Theme Config (optional `.streamlit/config.toml`):**
  ```toml
  [theme]
  primaryColor = "#2563EB"
  backgroundColor = "#FFFFFF"
  secondaryBackgroundColor = "#F8FAFC"
  textColor = "#0F172A"
  font = "sans serif"
  ```
