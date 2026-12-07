import { BrandMark } from './BrandMark'

export function SiteFooter({ version }: { version?: string }) {
  return (
    <footer className="site-footer">
      <div className="footer-inner">
        <span className="footer-brand"><BrandMark size={18} /> TraceLens{version ? ` ${version}` : ''}</span>
        <span>Built on the Evidence-Based AI Image Forensics research project (UTS 32040 Industry Project).</span>
        <span>Research prototype · not a forensic certification service</span>
      </div>
    </footer>
  )
}
