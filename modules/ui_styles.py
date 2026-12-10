"""
modules/ui_styles.py — Custom CSS theme and layout styling for CiteSense.

Replaces the default Streamlit look with a cohesive, modern academic-editorial
interface while preserving Streamlit's native widget accessibility and test hooks.
"""

import streamlit as st

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

:root {
    --cs-bg: #F8FAFC;
    --cs-surface: #FFFFFF;
    --cs-surface-subtle: #F1F5F9;
    --cs-border: #E2E8F0;
    --cs-border-strong: #CBD5E1;
    --cs-text: #0F172A;
    --cs-text-muted: #475569;
    --cs-text-light: #64748B;
    --cs-primary: #4F46E5;
    --cs-primary-hover: #4338CA;
    --cs-primary-soft: #EEF2FF;
    --cs-success: #059669;
    --cs-success-soft: #ECFDF5;
    --cs-success-border: #A7F3D0;
    --cs-danger: #DC2626;
    --cs-danger-soft: #FEF2F2;
    --cs-danger-border: #FECACA;
    --cs-warning: #D97706;
    --cs-warning-soft: #FFFBEB;
    --cs-warning-border: #FDE68A;
    --cs-neutral: #475569;
    --cs-neutral-soft: #F1F5F9;
    --cs-neutral-border: #CBD5E1;
    --cs-radius: 12px;
    --cs-shadow-sm: 0 1px 2px 0 rgba(15, 23, 42, 0.04);
    --cs-shadow-md: 0 4px 12px -2px rgba(15, 23, 42, 0.06), 0 2px 4px -2px rgba(15, 23, 42, 0.04);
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

/* Main container spacing & clean header chrome */
[data-testid="stHeader"] {
    background: rgba(248, 250, 252, 0.85);
    backdrop-filter: blur(8px);
    border-bottom: 1px solid rgba(226, 232, 240, 0.6);
}

.main .block-container,
[data-testid="stMainBlockContainer"] {
    padding-top: 2rem;
    padding-bottom: 3.5rem;
    max-width: 1220px;
}

/* Page header styling */
[data-testid="stHeading"] h2 {
    font-size: 1.75rem !important;
    font-weight: 700 !important;
    margin-bottom: 0.25rem !important;
    padding-bottom: 0.5rem;
    border-bottom: 2px solid var(--cs-border);
}

/* Sidebar styling */
[data-testid="stSidebar"] {
    background-color: var(--cs-surface);
    border-right: 1px solid var(--cs-border);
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
    border-color: var(--cs-border);
}

/* Hide default radio circle in sidebar nav */
[data-testid="stSidebar"] [role="radiogroup"] > label > div:first-child {
    display: none !important;
}

[data-testid="stSidebar"] [role="radiogroup"] > label[data-checked="true"],
[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked) {
    background: var(--cs-primary-soft) !important;
    border-color: rgba(79, 70, 229, 0.22) !important;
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
    border: 1px solid var(--cs-border);
    border-radius: var(--cs-radius);
    padding: 1rem 1.15rem;
    box-shadow: var(--cs-shadow-sm);
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}

[data-testid="stMetric"]:hover {
    transform: translateY(-1px);
    box-shadow: var(--cs-shadow-md);
}

[data-testid="stMetricLabel"] {
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--cs-text-light) !important;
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
    border: 1px solid var(--cs-border) !important;
    border-radius: var(--cs-radius) !important;
    box-shadow: var(--cs-shadow-sm);
}

/* Buttons */
.stButton > button[kind="primary"],
.stDownloadButton > button[kind="primary"] {
    background: linear-gradient(135deg, #4F46E5 0%, #4338CA 100%) !important;
    border: none !important;
    border-radius: 9px !important;
    font-weight: 600 !important;
    padding: 0.5rem 1.15rem !important;
    box-shadow: 0 2px 6px rgba(79, 70, 229, 0.25);
    transition: all 0.16s ease;
}

.stButton > button[kind="primary"]:hover,
.stDownloadButton > button[kind="primary"]:hover {
    box-shadow: 0 4px 12px rgba(79, 70, 229, 0.35);
    transform: translateY(-1px);
}

.stButton > button[kind="secondary"] {
    background: var(--cs-surface) !important;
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
    border: 2px dashed #C7D2FE !important;
    border-radius: var(--cs-radius) !important;
    padding: 1.5rem !important;
    transition: border-color 0.2s ease, background 0.2s ease;
}

[data-testid="stFileUploaderDropzone"]:hover {
    border-color: var(--cs-primary) !important;
    background: #F5F7FF;
}

/* Expanders */
[data-testid="stExpander"] {
    background: var(--cs-surface);
    border: 1px solid var(--cs-border) !important;
    border-radius: 10px !important;
    overflow: hidden;
}

/* Selectbox & Inputs */
[data-baseweb="select"] > div,
.stTextArea textarea,
.stNumberInput input {
    border-radius: 9px !important;
    border-color: var(--cs-border-strong) !important;
}

/* Reusable HTML component classes */
.cs-brand-card {
    background: linear-gradient(135deg, #EEF2FF 0%, #F8FAFC 100%);
    border: 1px solid #E0E7FF;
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
    color: #0F172A;
    line-height: 1.15;
    margin: 0;
}

.cs-brand-sub {
    font-size: 0.75rem;
    color: #4F46E5;
    font-weight: 600;
    margin: 0.1rem 0 0 0;
}

.cs-sidebar-card {
    background: #F8FAFC;
    border: 1px solid var(--cs-border);
    border-radius: 10px;
    padding: 0.75rem 0.9rem;
    margin: 0.5rem 0;
}

.cs-progress-track {
    width: 100%;
    height: 7px;
    background: #E2E8F0;
    border-radius: 999px;
    overflow: hidden;
    margin: 0.45rem 0 0.55rem 0;
}

.cs-progress-fill {
    height: 100%;
    background: linear-gradient(90deg, #4F46E5, #6366F1);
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
    background: #FFFFFF;
    border: 1px solid var(--cs-border);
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

.cs-dot-ok { background: #10B981; }
.cs-dot-warn { background: #F59E0B; }

.cs-hero-banner {
    background: linear-gradient(125deg, #FFFFFF 0%, #EEF2FF 65%, #E0E7FF 100%);
    border: 1px solid #C7D2FE;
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
    color: #4F46E5;
    margin-bottom: 0.3rem;
}

.cs-hero-desc {
    font-size: 0.96rem;
    color: #334155;
    line-height: 1.55;
    margin: 0;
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
    border: 1px solid var(--cs-border);
    border-radius: 11px;
    padding: 0.8rem 0.95rem;
    position: relative;
}

.cs-step-done {
    background: #F0FDF4;
    border-color: #BBF7D0;
}

.cs-step-active {
    background: #EEF2FF;
    border-color: #A5B4FC;
    box-shadow: 0 2px 8px rgba(79, 70, 229, 0.12);
}

.cs-step-num {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 700;
    color: var(--cs-text-light);
    margin-bottom: 0.2rem;
}

.cs-step-done .cs-step-num { color: #059669; }
.cs-step-active .cs-step-num { color: #4F46E5; }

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
    border: 1px solid #C7D2FE;
}

.cs-chip {
    display: inline-block;
    background: var(--cs-surface-subtle);
    border: 1px solid var(--cs-border);
    color: var(--cs-text-muted);
    border-radius: 6px;
    padding: 0.15rem 0.5rem;
    font-size: 0.74rem;
    font-weight: 500;
    margin-right: 0.35rem;
    margin-top: 0.25rem;
}

.cs-claim-panel {
    background: #F8FAFC;
    border: 1px solid var(--cs-border);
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
    border-bottom: 1px solid var(--cs-border);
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
    background: #FFFFFF;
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

.cs-breakdown-bar {
    display: flex;
    height: 12px;
    border-radius: 999px;
    overflow: hidden;
    background: #E2E8F0;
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
    color: var(--cs-text-light);
    margin-top: 0.15rem;
}
</style>
"""


def inject_custom_css() -> None:
    """Inject CiteSense's custom CSS into the Streamlit page."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
