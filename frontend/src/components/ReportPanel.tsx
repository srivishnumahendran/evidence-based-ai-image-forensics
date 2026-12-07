import { Download, FileText } from 'lucide-react'
import type { AnalysisResult } from '../api/types'
import { reportFileName } from '../lib/format'

type Props = { result: AnalysisResult | null; fileName?: string; appVersion?: string }

function sections(report: string) {
  return report.split(/\n\s*\n/).filter(Boolean).map(block => {
    const newline = block.indexOf('\n')
    return newline >= 0
      ? { heading: block.slice(0, newline), body: block.slice(newline + 1) }
      : { heading: 'Finding', body: block }
  })
}

export function ReportPanel({ result, fileName, appVersion }: Props) {
  function download() {
    if (!result) return
    const header = [
      'TraceLens analysis report',
      `Image: ${fileName ?? 'unknown'}`,
      `Generated: ${new Date().toISOString()}`,
      appVersion ? `Server version: ${appVersion}` : null,
      'Research prototype. Model outputs are not proof of an image\'s origin.',
    ].filter(Boolean).join('\n')
    const url = URL.createObjectURL(new Blob([`${header}\n\n${result.report}\n`], { type: 'text/plain;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = reportFileName(fileName)
    link.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  return (
    <section className="panel" id="report" aria-labelledby="report-title">
      <div className="panel-heading">
        <h2 id="report-title">Report</h2>
        <button type="button" className="button button-ghost" onClick={download} disabled={!result} data-testid="download-report">
          <Download size={16} aria-hidden="true" /> Download .txt
        </button>
      </div>
      {result ? (
        <div className="report" data-testid="report" tabIndex={0} role="region" aria-label="Report text (scrollable)">
          {sections(result.report).map((section, index) => (
            <div key={index} className="report-section">
              <h3>{section.heading}</h3>
              <p>{section.body}</p>
            </div>
          ))}
        </div>
      ) : (
        <div className="frame-empty small"><FileText size={24} aria-hidden="true" /><span>A structured report appears after analysis.</span></div>
      )}
    </section>
  )
}
