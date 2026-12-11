"""Run locally: streamlit run app.py."""
import sqlite3
import streamlit as st
from orbit.core import approvals
from orbit.core.budget import SETTINGS
from orbit.dashboard import data
from orbit.database.init_db import init_db


def main():
    st.set_page_config(page_title='ORBIT', layout='wide')
    st.title('ORBIT')
    path = data.database_path()
    st.caption(f'Database: {path}')
    try:
        init_db(path)
        if data.is_demo(path):
            st.warning('SEED DEMO — fictional data, payments, sources, and approvals.')
        st.header('Overview')
        values = data.overview(path)
        target = 2_000_000
        columns = st.columns(4)
        columns[0].metric('Revenue received (VND)', f"{values['revenue_vnd']:,.0f}")
        columns[1].metric('API cost this month (USD)', f"${values['month_cost_usd']:,.2f}")
        columns[2].metric('Qualified leads', values['qualified_leads'])
        columns[3].metric('Paid orders', values['paid_orders'])
        st.progress(min(1.0, max(0.0, values['revenue_vnd'] / target)), text=f'Revenue target: {target:,.0f} VND')
        st.write(f"API cost today: ${values['day_cost_usd']:,.2f} / ${SETTINGS['MAX_DAILY_API_COST']:,.2f} daily hard cap")
        st.caption(f"Monthly soft warning: ${SETTINGS['MONTHLY_API_COST_WARNING']:,.2f} USD")
        if values['month_cost_usd'] >= SETTINGS['MONTHLY_API_COST_WARNING']:
            st.warning('Monthly API cost planning threshold reached.')
        if values['day_cost_usd'] >= SETTINGS['MAX_DAILY_API_COST']:
            st.error('Daily API cost cap reached.')

        st.header('Opportunities')
        all_opportunities = data.opportunities(path)
        niche = st.selectbox('Niche', [None] + sorted({r['niche'] for r in all_opportunities}), format_func=lambda v: 'All' if v is None else v)
        status = st.selectbox('Status', [None] + sorted({r['status'] for r in all_opportunities}), format_func=lambda v: 'All' if v is None else v)
        st.dataframe(data.opportunities(path, niche=niche, status=status), hide_index=True)
        st.header('Products')
        st.dataframe(data.products(path), hide_index=True)
        st.header('Leads')
        st.dataframe(data.leads(path), hide_index=True)
        st.header('Approvals')
        st.caption('Decisions only. Executing any gated action still requires its exact approved action and payload.')
        pending = data.pending_approvals(path)
        if not pending:
            st.info('No pending approval requests.')
        for request in pending:
            st.subheader(f"Request {request['id']}: {request['action_type']}")
            st.code(request['payload_json'], language='json')
            for approved, label in ((True, 'Approve'), (False, 'Reject')):
                if st.button(label, key=f"{label}-{request['id']}"):
                    try:
                        approvals.decide(request['id'], approved=approved, path=path)
                    except ValueError as error:
                        st.warning(str(error))
                    st.rerun()
        st.header('Finance')
        finance = data.finance(path)
        st.dataframe(finance['transactions'], hide_index=True)
        st.subheader('Revenue by product (VND)')
        st.dataframe(finance['revenue_by_product'], hide_index=True)
        st.subheader('Daily API cost (USD)')
        if finance['daily_costs']:
            st.line_chart(finance['daily_costs'], x='date', y='api_cost_usd')
        else:
            st.info('No daily metrics yet.')
        st.header('Agent Logs')
        st.dataframe(data.recent_tasks(path), hide_index=True)
        lines = data.latest_log_lines()
        st.code('\n'.join(lines) if lines else 'No JSONL log lines yet.', language='json')
    except (sqlite3.Error, OSError) as error:
        st.error(f'Unable to read local ORBIT data: {error}')
        st.stop()


if __name__ == '__main__':
    main()
