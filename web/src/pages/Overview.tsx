import { Activity, ArrowRight, CircleAlert, CircleCheck, FileSearch, Files, Fingerprint, Plus, ShieldCheck, TriangleAlert } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { useReducedMotion } from 'framer-motion'
import { Badge, Empty, ErrorState, Loading, PageHeader, Panel } from '../components/common'
import { CaseTable, investigationPath } from '../components/CaseTable'
import { api } from '../services/api'
import { useResource } from '../hooks/useResource'
import type { CaseRecord } from '../types/api'
import { evidenceInfo, formatDate, label, shortId } from '../utils/display'

const riskGroups = [
  { key: 'HIGH', name: 'High', color: '#ff6973' },
  { key: 'MEDIUM', name: 'Medium', color: '#ffbf69' },
  { key: 'LOW', name: 'Low', color: '#40d99a' },
  { key: 'INCONCLUSIVE', name: 'Inconclusive', color: '#85a99a' },
  { key: null, name: 'Unassessed', color: '#486558' },
] as const

function RiskChart({ cases }: { cases: CaseRecord[] }) {
  const reduced = useReducedMotion()
  const distribution = riskGroups.map(group => ({ ...group, count: cases.filter(record => record.risk_level === group.key).length }))
  const chartData = distribution.filter(group => group.count > 0)
  return <div className="risk-chart">
    <div className="chart-graphic" aria-hidden={cases.length === 0}>
      <div className="chart-center"><strong>{cases.length.toLocaleString()}</strong><span>{cases.length === 1 ? 'case' : 'cases'}</span></div>
      {cases.length ? <ResponsiveContainer width="100%" height={165}>
        <PieChart><Pie data={chartData} dataKey="count" nameKey="name" innerRadius={55} outerRadius={71} paddingAngle={chartData.length > 1 ? 3 : 0}
          startAngle={90} endAngle={-270} stroke="none" isAnimationActive={!reduced} animationDuration={500}>
          {chartData.map(group => <Cell key={group.name} fill={group.color} />)}
        </Pie>
        <Tooltip contentStyle={{ background: '#11271d', border: '1px solid #2a4638', borderRadius: 8, color: '#f1f8f3' }}
          itemStyle={{ color: '#f1f8f3' }} />
        </PieChart>
      </ResponsiveContainer> : <div className="empty-ring" />}
    </div>
    <ul className="risk-legend" aria-label="Cases by advisory risk level">{distribution.map(group => <li key={group.name}>
      <span className="legend-dot" style={{ background: group.color }} /><span>{group.name}</span><strong>{group.count.toLocaleString()}</strong>
    </li>)}</ul>
  </div>
}

const actions = [
  { name: 'New Investigation', description: 'Preserve and analyze evidence', icon: Plus, to: '/workspace/new' },
  { name: 'Browse Evidence', description: 'Inspect original records', icon: FileSearch, to: '/workspace/evidence' },
  { name: 'Verify Integrity', description: 'Choose evidence to verify', icon: Fingerprint, to: '/workspace/evidence?mode=verify' },
  { name: 'Generate Report', description: 'Create or download a PDF', icon: Files, to: '/workspace/reports' },
]

export default function Overview() {
  const { data, error, loading, refresh } = useResource(api.allCases)
  const recent = data?.slice(0, 5) || []
  const stats = [
    { title: 'Total Investigations', value: data?.length, icon: FileSearch, tone: 'green' },
    { title: 'High Risk Cases', value: data?.filter(record => record.risk_level === 'HIGH').length, icon: TriangleAlert, tone: 'red' },
    { title: 'Completed Analyses', value: data?.filter(record => record.analysis_status === 'ANALYSIS_COMPLETED').length, icon: CircleCheck, tone: 'green' },
    { title: 'Failed Analyses', value: data?.filter(record => record.analysis_status === 'ANALYSIS_FAILED').length, icon: CircleAlert, tone: 'amber' },
    { title: 'Preserved Evidence', value: data?.length, icon: ShieldCheck, tone: 'green' },
  ]

  return <div className="page-stack">
    <PageHeader title="Investigation Overview" description="Monitor your evidence, investigations and forensic integrity.">
      <Link className="button button-primary" to="/workspace/new"><Plus size={17} />New Investigation</Link>
    </PageHeader>
    <ErrorState error={error} retry={refresh} />
    <div className="stats-grid">
      {stats.map(stat => <section className="stat-card" key={stat.title}>
        <span className={'stat-icon ' + stat.tone}><stat.icon size={17} /></span>
        <div><h2>{stat.title}</h2><p>{stat.value?.toLocaleString() ?? (loading ? '…' : '—')}</p></div>
      </section>)}
    </div>
    <div className="overview-grid">
      <Panel title="Investigation Activity" description="Most recently created case records." action={<Activity size={19} className="panel-icon" />}>
        {loading && <Loading />}
        {data && (recent.length ? <ul className="activity-list">{recent.map(record => {
          const item = evidenceInfo[record.evidence_type]
          return <li key={record.case_id}>
            <span className="activity-icon"><item.icon size={17} /></span>
            <div><Link className="mono case-link" title={record.case_id} to={investigationPath(record.case_id)}>{shortId(record.case_id)}</Link>
              <p>{item.name} · {formatDate(record.created_at)}</p></div>
            <div className="activity-badges"><Badge value={record.risk_level}>{label(record.risk_level || 'UNASSESSED')}</Badge><Badge value={record.analysis_status} /></div>
          </li>
        })}</ul> : <Empty title="No activity yet" description="Your preserved investigations will appear here." />)}
      </Panel>
      <Panel title="Risk Distribution" description="Advisory risk levels across stored cases.">
        {loading && <Loading />}
        {data && <RiskChart cases={data} />}
      </Panel>
    </div>
    <Panel title="Recent Investigations" action={<Link className="text-link" to="/workspace/investigations">View all <ArrowRight size={15} /></Link>}>
      {loading && <Loading />}
      {data && (recent.length ? <CaseTable cases={recent} compact /> : <Empty title="No investigations yet" description="Start by preserving a suspicious email, text message, or advertisement.">
        <Link className="button button-small" to="/workspace/new"><Plus size={15} />Start investigation</Link>
      </Empty>)}
    </Panel>
    <Panel title="Quick Actions">
      <div className="quick-grid">{actions.map(action => <Link className="quick-card" to={action.to} key={action.name}>
        <span className="activity-icon"><action.icon size={18} /></span><span><strong>{action.name}</strong><small>{action.description}</small></span><ArrowRight className="quick-arrow" size={15} />
      </Link>)}</div>
    </Panel>
  </div>
}
