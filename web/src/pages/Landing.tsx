import { useState } from 'react'
import { ArrowDown, ArrowRight, ArrowUpRight, FileText, Fingerprint, FolderSearch, LockKeyhole, Menu, ScanLine, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Brand, Dialog } from '../components/common'
import { Preview } from '../components/Preview'

const navigation = [['Overview', '#overview'], ['Features', '#features'], ['How it works', '#how-it-works'], ['Security', '#security']]
const capabilities = [
  { title: 'Advisory scam analysis', description: 'Review suspicious emails, SMS messages, and advertisements. Findings link back to exact quotes in the evidence.', icon: ScanLine },
  { title: 'Evidence preservation', description: 'Keep the original submission with its collection timestamp and a SHA-256 fingerprint.', icon: ShieldCheck },
  { title: 'Forensic reporting', description: 'Export a case as a PDF. ScamShield verifies the stored report’s digest before download.', icon: FileText },
]
const steps = [
  { title: 'Submit the communication', description: 'Choose Email, SMS, or Advertisement and paste the original message.', icon: FileText },
  { title: 'Preserve and analyze', description: 'The API records the original text and its digest before running the configured analysis provider.', icon: ShieldCheck },
  { title: 'Review and verify', description: 'Inspect quoted evidence, review the forensic history, and verify integrity before sharing a report.', icon: FolderSearch },
]

export default function Landing() {
  const [menu, setMenu] = useState(false)
  return <div className="landing">
    <header className="landing-header">
      <div className="landing-nav-wrap">
        <Brand />
        <nav aria-label="Platform navigation">{navigation.map(([title, anchor]) => <a href={anchor} key={anchor}>{title}</a>)}</nav>
        <Link className="button nav-cta" to="/workspace">Launch Workspace <ArrowUpRight size={16} /></Link>
        <button type="button" className="icon-button landing-menu" onClick={() => setMenu(true)} aria-label="Open navigation"><Menu size={23} /></button>
      </div>
    </header>
    {menu && <Dialog title="ScamShield AI" onClose={() => setMenu(false)} drawer>
      <nav className="landing-drawer-nav" aria-label="Platform navigation">
        {navigation.map(([title, anchor]) => <a href={anchor} key={anchor} onClick={() => setMenu(false)}>{title}</a>)}
        <Link className="button button-primary" to="/workspace">Launch Workspace <ArrowRight size={16} /></Link>
      </nav>
    </Dialog>}
    <main>
      <section className="hero" id="overview" aria-labelledby="hero-title">
        <div className="hero-light" />
        <div className="hero-copy">
          <p className="eyebrow"><ShieldCheck size={15} /> Digital evidence workstation</p>
          <h1 id="hero-title">Investigate the suspicious.<br /><em>Preserve the evidence.</em></h1>
          <p className="hero-description">An intelligent investigation workstation that analyzes suspicious digital communications while preserving their forensic integrity.</p>
          <div className="hero-actions">
            <Link className="button button-primary" to="/workspace/new">Start Investigation <ArrowRight size={18} /></Link>
            <a className="button button-explore" href="#features">Explore Platform <ArrowDown size={16} /></a>
          </div>
        </div>
        <Preview />
      </section>
      <section className="landing-section" id="features">
        <div className="section-intro"><p className="section-label">Platform capabilities</p><h2>Build the case from the original evidence.</h2>
          <p>Review suspicious communications, track each analysis attempt, and export a forensic record from one workspace.</p></div>
        <div className="feature-grid">{capabilities.map(item => <article key={item.title} className="feature-card">
          <span className="feature-icon"><item.icon size={23} /></span><h3>{item.title}</h3><p>{item.description}</p>
        </article>)}</div>
      </section>
      <section className="landing-section landing-workflow" id="how-it-works">
        <div className="section-intro"><p className="section-label">How it works</p><h2>From first submission to forensic report.</h2></div>
        <ol className="workflow-grid">{steps.map(step => <li key={step.title}><span className="workflow-icon"><step.icon size={21} /></span>
          <h3>{step.title}</h3><p>{step.description}</p></li>)}</ol>
      </section>
      <section className="landing-section landing-security" id="security">
        <div className="section-intro"><p className="section-label">Privacy and security</p><h2>Know what’s shared. Know what’s preserved.</h2></div>
        <div className="security-grid">
          <article className="feature-card"><span className="feature-icon"><Fingerprint size={23} /></span><h3>Verify evidence integrity</h3>
            <p>Compare the calculated SHA-256 digest with the recorded baseline. Each verification is recorded in the forensic event history.</p></article>
          <article className="feature-card"><span className="feature-icon"><LockKeyhole size={23} /></span><h3>Control external sharing</h3>
            <p>External AI analysis requires explicit acknowledgement before evidence is shared. Mock mode preserves evidence locally and returns an inconclusive result.</p></article>
        </div>
      </section>
      <section className="landing-section final-cta">
        <div><h2>Open a new investigation.</h2><p>Start with a suspicious email, message, or advertisement.</p></div>
        <Link className="button button-primary" to="/workspace/new">Start Investigation <ArrowRight size={18} /></Link>
      </section>
    </main>
    <footer className="landing-footer"><Brand compact /><span>Advisory scam-content investigation</span><Link to="/workspace">Workspace <ArrowUpRight size={15} /></Link></footer>
  </div>
}
