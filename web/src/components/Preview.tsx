import { Activity, ArrowUpRight, CircleCheck, CirclePlus, Files, Fingerprint, FolderSearch, LayoutGrid, Mail, MessagesSquare, ShieldCheck, TriangleAlert } from 'lucide-react'

const rows = [
  { id: 'CASE-1048', type: 'Email', risk: 'High', color: 'red', icon: Mail },
  { id: 'CASE-1047', type: 'SMS', risk: 'Medium', color: 'amber', icon: MessagesSquare },
  { id: 'CASE-1046', type: 'Email', risk: 'Low', color: 'green', icon: Mail },
]

export function Preview() {
  return <figure className="preview-figure" aria-label="Illustrative workstation preview">
    <div className="stage-grid" />
    <div className="preview-devices" aria-hidden="true">
      <div className="desktop-preview">
        <div className="preview-chrome"><span className="chrome-dots"><i /><i /><i /></span><span><ShieldCheck size={12} /> ScamShield AI / Workspace</span><span /></div>
        <div className="preview-app">
          <div className="preview-sidebar">
            <div className="preview-brand"><span><ShieldCheck size={15} /></span> ScamShield AI</div>
            <div className="preview-nav">
              <span className="active"><LayoutGrid />Overview</span><span><CirclePlus />New Investigation</span><span><FolderSearch />Investigations</span>
              <span><Fingerprint />Evidence Vault</span><span><Files />Reports</span>
            </div>
            <div className="preview-sidebar-foot"><span /> API online</div>
          </div>
          <div className="preview-main">
            <div className="preview-top"><span>Workspace <b> / </b> Overview</span><span><i /> Mockup</span></div>
            <div className="preview-content">
              <div className="preview-heading"><div><strong>Investigation Overview</strong><span>Monitor evidence, investigations and forensic integrity.</span></div><span><CirclePlus size={11} /> New investigation</span></div>
              <div className="preview-kpis">
                <div><FolderSearch /><span>Total investigations</span><strong>24</strong></div>
                <div><TriangleAlert /><span>High risk cases</span><strong>06</strong></div>
                <div><CircleCheck /><span>Completed analyses</span><strong>21</strong></div>
                <div><ShieldCheck /><span>Preserved evidence</span><strong>24</strong></div>
              </div>
              <div className="preview-lower">
                <div className="preview-activity">
                  <div className="preview-panel-title">Investigation Activity <Activity size={12} /></div>
                  {rows.map(row => <div key={row.id} className="preview-row">
                    <span className="preview-row-icon"><row.icon size={13} /></span>
                    <div><strong>{row.id}</strong><span>{row.type} · Completed</span></div>
                    <span className={'preview-risk ' + row.color}>{row.risk}</span>
                    <ArrowUpRight size={10} />
                  </div>)}
                </div>
                <div className="preview-chart-card">
                  <div className="preview-panel-title">Risk Distribution</div>
                  <div className="preview-chart"><span>24<small>cases</small></span></div>
                  <div className="preview-legend"><span>High</span><span>Medium</span><span>Low</span></div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
      <div className="phone-preview">
        <div className="phone-camera" />
        <div className="phone-brand"><ShieldCheck size={17} /> ScamShield AI</div>
        <div className="phone-caption">EVIDENCE VAULT</div>
        <strong>Evidence<br />Integrity</strong>
        <div className="phone-card"><Fingerprint size={24} /><span>SHA-256 verified</span><small>CASE-1048</small></div>
        <div className="phone-hash"><span>Recorded fingerprint</span><code>bf27a9dc3b12a6f1…<wbr />9c6da4c0</code></div>
        <div className="phone-status"><CircleCheck size={13} /> Evidence preserved</div>
      </div>
    </div>
    <figcaption><span /> Illustrative workstation preview · Sample data</figcaption>
  </figure>
}
