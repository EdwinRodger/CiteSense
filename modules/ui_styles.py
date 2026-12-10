"""
modules/ui_styles.py — Custom dark-mode CSS theme and layout styling for CiteSense.

Replaces the default Streamlit look with a cohesive dark academic-editorial
interface while preserving Streamlit's native sidebar/header controls and test hooks.
"""

import streamlit as st

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

:root {
    --cs-bg: #0B1120;
    --cs-surface: #111827;
    --cs-surface-elevated: #162032;
    --cs-surface-subtle: #1E293B;
    --cs-border: #1E293B;
    --cs-border-strong: #334155;
    --cs-text: #F1F5F9;
    --cs-text-muted: #94A3B8;
    --cs-text-light: #64748B;
    --cs-primary: #818CF8;
    --cs-primary-solid: #6366F1;
    --cs-primary-hover: #4F46E5;
    --cs-primary-soft: rgba(99, 102, 241, 0.14);
    --cs-primary-border: rgba(129, 140, 248, 0.30);
    --cs-success: #34D399;
    --cs-success-soft: rgba(16, 185, 129, 0.14);
    --cs-success-border: rgba(52, 211, 153, 0.30);
    --cs-danger: #F87171;
    --cs-danger-soft: rgba(239, 68, 68, 0.14);
    --cs-danger-border: rgba(248, 113, 113, 0.30);
    --cs-warning: #FBBF24;
    --cs-warning-soft: rgba(245, 158, 11, 0.14);
    --cs-warning-border: rgba(251, 191, 36, 0.30);
    --cs-neutral: #94A3B8;
    --cs-neutral-soft: rgba(148, 163, 184, 0.12);
    --cs-neutral-border: rgba(148, 163, 184, 0.25);
    --cs-radius: 12px;
    --cs-shadow-sm: 0 1px 3px 0 rgba(0, 0, 0, 0.35);
    --cs-shadow-md: 0 6px 18px -4px rgba(0, 0, 0, 0.45);
}

/* Base typography (avoid overriding Material icon fonts) */
html, body, .stApp {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    color: var(--cs-text);
    background-color: var(--cs-bg);
}

h1, h2, h3, h4,
[data-testid="stHeading"] h1,
[data-testid="stHeading"] h2,
[data-testid="stHeading"] h3 {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    letter-spacing: -0.02em;
    color: var(--cs-text);
}

code, pre, .cs-mono {
    font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace !important;
}

/* Hide Streamlit default sidebar and top header chrome for a webpage layout */
[data-testid="stSidebar"],
[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="stHeader"],
[data-testid="stToolbar"] {
    display: none !important;
}

.main .block-container,
[data-testid="stMainBlockContainer"] {
    padding-top: 1rem !important;
    padding-bottom: 3.5rem;
    max-width: 1200px;
}

/* Sticky webpage-style top navbar */
.st-key-top_navbar_shell {
    background: rgba(17, 24, 39, 0.92);
    backdrop-filter: blur(12px);
    border: 1px solid var(--cs-border-strong);
    border-radius: 14px;
    padding: 0.5rem 0.85rem;
    margin-bottom: 1.35rem;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.35);
}

.st-key-top_navbar_shell [data-testid="stHorizontalBlock"] {
    align-items: center !important;
    gap: 0.35rem !important;
}

/* Nav link buttons inside top navbar */
.st-key-top_navbar_shell .stButton > button[kind="secondary"] {
    background: transparent !important;
    border: 1px solid transparent !important;
    border-radius: 9px !important;
    color: var(--cs-text-muted) !important;
    font-size: 0.84rem !important;
    font-weight: 500 !important;
    padding: 0.42rem 0.6rem !important;
    box-shadow: none !important;
    white-space: nowrap !important;
}

.st-key-top_navbar_shell .stButton > button[kind="secondary"]:hover {
    background: var(--cs-surface-subtle) !important;
    color: var(--cs-text) !important;
    border-color: transparent !important;
}

.st-key-top_navbar_shell .stButton > button[kind="primary"] {
    background: var(--cs-primary-soft) !important;
    border: 1px solid var(--cs-primary-border) !important;
    border-radius: 9px !important;
    color: var(--cs-primary) !important;
    font-size: 0.84rem !important;
    font-weight: 600 !important;
    padding: 0.42rem 0.6rem !important;
    box-shadow: none !important;
    transform: none !important;
    white-space: nowrap !important;
}

/* Settings popover button in top navbar */
.st-key-top_navbar_shell [data-testid="stPopover"] > button {
    background: var(--cs-surface-elevated) !important;
    border: 1px solid var(--cs-border-strong) !important;
    border-radius: 9px !important;
    color: var(--cs-text) !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    padding: 0.4rem 0.7rem !important;
    white-space: nowrap !important;
}

.st-key-top_navbar_shell [data-testid="stPopover"] > button:hover {
    border-color: var(--cs-primary-border) !important;
    color: var(--cs-primary) !important;
}

.st-key-top_navbar_shell [data-testid="stElementContainer"],
.st-key-top_navbar_shell [data-testid="stMarkdownContainer"] {
    margin: 0 !important;
    padding: 0 !important;
}

.cs-nav-brand {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 100%;
    height: 38px;
    padding: 0;
    margin: 0;
}

.cs-nav-brand-name {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.08rem;
    font-weight: 800;
    color: var(--cs-text);
    letter-spacing: -0.02em;
    line-height: 1.1;
}

.cs-nav-brand-tag {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    font-weight: 600;
    color: var(--cs-primary);
    background: var(--cs-primary-soft);
    border: 1px solid var(--cs-primary-border);
    border-radius: 5px;
    padding: 0.08rem 0.35rem;
}

.cs-footer {
    margin-top: 2.5rem;
    padding-top: 1rem;
    border-top: 1px solid var(--cs-border-strong);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.5rem;
    font-size: 0.78rem;
    color: var(--cs-text-light);
}

/* Page header styling */
[data-testid="stHeading"] h2 {
    font-size: 1.75rem !important;
    font-weight: 700 !important;
    margin-bottom: 0.25rem !important;
    padding-bottom: 0.5rem;
    border-bottom: 1px solid var(--cs-border-strong);
}

/* Sidebar styling */
[data-testid="stSidebar"] {
    background-color: var(--cs-surface);
    border-right: 1px solid var(--cs-border-strong);
}

[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    padding-top: 1.25rem;
}

/* Transform sidebar radio into sleek vertical nav pills */
[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 0.3rem;
}

[data-testid="stSidebar"] [role="radiogroup"] > label {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 10px;
    padding: 0.55rem 0.85rem !important;
    margin: 0 !important;
    transition: all 0.16s ease;
    cursor: pointer;
    width: 100%;
}

[data-testid="stSidebar"] [role="radiogroup"] > label:hover {
    background: var(--cs-surface-subtle);
    border-color: var(--cs-border-strong);
}

/* Hide default radio circle in sidebar nav */
[data-testid="stSidebar"] [role="radiogroup"] > label > div:first-child {
    display: none !important;
}

[data-testid="stSidebar"] [role="radiogroup"] > label[data-checked="true"],
[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked) {
    background: var(--cs-primary-soft) !important;
    border-color: var(--cs-primary-border) !important;
    box-shadow: inset 3px 0 0 var(--cs-primary);
}

[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked) p {
    color: var(--cs-primary) !important;
    font-weight: 600 !important;
}

[data-testid="stSidebar"] [role="radiogroup"] > label p {
    font-size: 0.9rem !important;
    font-weight: 500;
    color: var(--cs-text-muted);
    margin: 0;
}

/* Metric cards */
[data-testid="stMetric"] {
    background: var(--cs-surface);
    border: 1px solid var(--cs-border-strong);
    border-radius: var(--cs-radius);
    padding: 1rem 1.15rem;
    box-shadow: var(--cs-shadow-sm);
    transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
}

[data-testid="stMetric"]:hover {
    transform: translateY(-1px);
    box-shadow: var(--cs-shadow-md);
    border-color: var(--cs-primary-border);
}

[data-testid="stMetricLabel"] {
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--cs-text-muted) !important;
}

[data-testid="stMetricValue"] {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    font-size: 1.75rem !important;
    font-weight: 700 !important;
    color: var(--cs-text) !important;
}

/* Containers with border=True */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--cs-surface);
    border: 1px solid var(--cs-border-strong) !important;
    border-radius: var(--cs-radius) !important;
    box-shadow: var(--cs-shadow-sm);
}

/* Buttons */
.stButton > button[kind="primary"],
.stDownloadButton > button[kind="primary"] {
    background: linear-gradient(135deg, #6366F1 0%, #4F46E5 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 9px !important;
    font-weight: 600 !important;
    padding: 0.5rem 1.15rem !important;
    box-shadow: 0 2px 10px rgba(99, 102, 241, 0.30);
    transition: all 0.16s ease;
}

.stButton > button[kind="primary"]:hover,
.stDownloadButton > button[kind="primary"]:hover {
    box-shadow: 0 4px 16px rgba(99, 102, 241, 0.45);
    transform: translateY(-1px);
}

.stButton > button[kind="secondary"] {
    background: var(--cs-surface-elevated) !important;
    border: 1px solid var(--cs-border-strong) !important;
    border-radius: 9px !important;
    font-weight: 500 !important;
    color: var(--cs-text) !important;
    transition: all 0.15s ease;
}

.stButton > button[kind="secondary"]:hover {
    background: var(--cs-surface-subtle) !important;
    border-color: var(--cs-primary) !important;
    color: var(--cs-primary) !important;
}

/* File uploader dropzone */
[data-testid="stFileUploaderDropzone"] {
    background: var(--cs-surface);
    border: 2px dashed var(--cs-border-strong) !important;
    border-radius: var(--cs-radius) !important;
    padding: 1.5rem !important;
    transition: border-color 0.2s ease, background 0.2s ease;
}

[data-testid="stFileUploaderDropzone"]:hover {
    border-color: var(--cs-primary) !important;
    background: var(--cs-surface-elevated);
}

/* Expanders */
[data-testid="stExpander"] {
    background: var(--cs-surface-elevated);
    border: 1px solid var(--cs-border-strong) !important;
    border-radius: 10px !important;
    overflow: hidden;
}

/* Selectbox & Inputs */
[data-baseweb="select"] > div,
.stTextArea textarea,
.stNumberInput input {
    border-radius: 9px !important;
    border-color: var(--cs-border-strong) !important;
    background-color: var(--cs-surface-elevated) !important;
    color: var(--cs-text) !important;
}

/* Reusable HTML component classes */
.cs-brand-card {
    background: linear-gradient(135deg, rgba(99, 102, 241, 0.16) 0%, rgba(17, 24, 39, 0.95) 100%);
    border: 1px solid var(--cs-primary-border);
    border-radius: 12px;
    padding: 0.9rem 1rem;
    margin-bottom: 0.75rem;
}

.cs-brand-row {
    display: flex;
    align-items: center;
    gap: 0.65rem;
}

.cs-brand-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.2rem;
    font-weight: 800;
    color: var(--cs-text);
    line-height: 1.15;
    margin: 0;
}

.cs-brand-sub {
    font-size: 0.75rem;
    color: var(--cs-primary);
    font-weight: 600;
    margin: 0.1rem 0 0 0;
}

.cs-sidebar-card {
    background: var(--cs-surface-elevated);
    border: 1px solid var(--cs-border-strong);
    border-radius: 10px;
    padding: 0.75rem 0.9rem;
    margin: 0.5rem 0;
}

.cs-progress-track {
    width: 100%;
    height: 7px;
    background: var(--cs-surface-subtle);
    border-radius: 999px;
    overflow: hidden;
    margin: 0.45rem 0 0.55rem 0;
}

.cs-progress-fill {
    height: 100%;
    background: linear-gradient(90deg, #6366F1, #818CF8);
    border-radius: 999px;
    transition: width 0.3s ease;
}

.cs-stat-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 0.4rem;
    margin-top: 0.35rem;
}

.cs-stat-pill {
    background: var(--cs-surface);
    border: 1px solid var(--cs-border-strong);
    border-radius: 7px;
    padding: 0.3rem 0.5rem;
    font-size: 0.74rem;
    color: var(--cs-text-muted);
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.cs-stat-pill strong {
    color: var(--cs-text);
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
}

.cs-status-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    padding: 0.35rem 0.65rem;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    margin-top: 0.4rem;
}

.cs-status-ok {
    background: var(--cs-success-soft);
    color: var(--cs-success);
    border: 1px solid var(--cs-success-border);
}

.cs-status-warn {
    background: var(--cs-warning-soft);
    color: var(--cs-warning);
    border: 1px solid var(--cs-warning-border);
}

.cs-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    display: inline-block;
}

.cs-dot-ok { background: #34D399; }
.cs-dot-warn { background: #FBBF24; }

.cs-hero-banner {
    background: linear-gradient(125deg, #111827 0%, #172036 65%, rgba(99, 102, 241, 0.16) 100%);
    border: 1px solid var(--cs-primary-border);
    border-radius: 14px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1.15rem;
    box-shadow: var(--cs-shadow-sm);
}

.cs-hero-kicker {
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--cs-primary);
    margin-bottom: 0.3rem;
}

.cs-hero-desc {
    font-size: 0.96rem;
    color: var(--cs-text-muted);
    line-height: 1.55;
    margin: 0;
}

.cs-hero-desc strong {
    color: var(--cs-text);
}

.cs-stepper {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 0.75rem;
    margin: 0.75rem 0 1.25rem 0;
}

@media (max-width: 768px) {
    .cs-stepper {
        grid-template-columns: repeat(2, 1fr);
    }
}

.cs-step {
    background: var(--cs-surface);
    border: 1px solid var(--cs-border-strong);
    border-radius: 11px;
    padding: 0.8rem 0.95rem;
}

.cs-step-done {
    background: rgba(16, 185, 129, 0.09);
    border-color: var(--cs-success-border);
}

.cs-step-active {
    background: var(--cs-primary-soft);
    border-color: var(--cs-primary-border);
    box-shadow: 0 2px 10px rgba(99, 102, 241, 0.18);
}

.cs-step-num {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 700;
    color: var(--cs-text-light);
    margin-bottom: 0.2rem;
}

.cs-step-done .cs-step-num { color: var(--cs-success); }
.cs-step-active .cs-step-num { color: var(--cs-primary); }

.cs-step-title {
    font-weight: 600;
    font-size: 0.86rem;
    color: var(--cs-text);
}

.cs-step-sub {
    font-size: 0.75rem;
    color: var(--cs-text-muted);
    margin-top: 0.15rem;
}

.cs-badge {
    display: inline-flex;
    align-items: center;
    padding: 0.2rem 0.6rem;
    border-radius: 999px;
    font-size: 0.73rem;
    font-weight: 700;
    letter-spacing: 0.03em;
    font-family: 'JetBrains Mono', monospace;
}

.cs-badge-CONTRADICTION {
    background: var(--cs-danger-soft);
    color: var(--cs-danger);
    border: 1px solid var(--cs-danger-border);
}

.cs-badge-SUPPORT {
    background: var(--cs-success-soft);
    color: var(--cs-success);
    border: 1px solid var(--cs-success-border);
}

.cs-badge-POTENTIAL_CONFLICT {
    background: var(--cs-warning-soft);
    color: var(--cs-warning);
    border: 1px solid var(--cs-warning-border);
}

.cs-badge-NEUTRAL {
    background: var(--cs-neutral-soft);
    color: var(--cs-neutral);
    border: 1px solid var(--cs-neutral-border);
}

.cs-badge-info {
    background: var(--cs-primary-soft);
    color: var(--cs-primary);
    border: 1px solid var(--cs-primary-border);
}

.cs-chip {
    display: inline-block;
    background: var(--cs-surface-subtle);
    border: 1px solid var(--cs-border-strong);
    color: var(--cs-text-muted);
    border-radius: 6px;
    padding: 0.15rem 0.5rem;
    font-size: 0.74rem;
    font-weight: 500;
    margin-right: 0.35rem;
    margin-top: 0.25rem;
}

.cs-claim-panel {
    background: var(--cs-surface-elevated);
    border: 1px solid var(--cs-border-strong);
    border-radius: 10px;
    padding: 0.85rem 1rem;
    height: 100%;
}

.cs-claim-panel-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.4rem;
    margin-bottom: 0.5rem;
    padding-bottom: 0.45rem;
    border-bottom: 1px solid var(--cs-border-strong);
}

.cs-paper-title {
    font-weight: 600;
    font-size: 0.85rem;
    color: var(--cs-text);
}

.cs-page-pill {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 600;
    background: var(--cs-surface);
    border: 1px solid var(--cs-border-strong);
    color: var(--cs-text-muted);
    padding: 0.12rem 0.45rem;
    border-radius: 6px;
}

.cs-claim-body {
    font-size: 0.92rem;
    line-height: 1.55;
    color: var(--cs-text);
    margin-bottom: 0.55rem;
}

.cs-breakdown-card {
    background: var(--cs-surface);
    border: 1px solid var(--cs-border-strong);
    border-radius: 12px;
    padding: 0.9rem 1.1rem;
    margin: 0.75rem 0 1rem 0;
}

.cs-breakdown-bar {
    display: flex;
    height: 12px;
    border-radius: 999px;
    overflow: hidden;
    background: var(--cs-surface-subtle);
    margin: 0.5rem 0 0.4rem 0;
}

.cs-page-subtitle {
    font-size: 0.94rem;
    color: var(--cs-text-muted);
    margin-top: -0.25rem;
    margin-bottom: 1.1rem;
    line-height: 1.5;
}

.cs-paper-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    padding: 0.2rem 0;
}

.cs-paper-name {
    font-weight: 600;
    font-size: 0.93rem;
    color: var(--cs-text);
}

.cs-paper-meta {
    font-size: 0.78rem;
    color: var(--cs-text-muted);
    margin-top: 0.15rem;
}
</style>
"""


def inject_custom_css() -> None:
    """Inject CiteSense's custom dark-mode CSS into the Streamlit page."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
