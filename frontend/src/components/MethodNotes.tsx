const REPO = 'https://github.com/srivishnumahendran/evidence-based-ai-image-forensics'

export function MethodNotes() {
  return (
    <section className="method" id="method" aria-labelledby="method-title">
      <h2 id="method-title">How to read the results</h2>
      <div className="method-grid">
        <div>
          <h3><span className="step">1</span> Prediction</h3>
          <p>A DeiT-Tiny classifier, trained on Tiny-GenImage, gives a score and a verdict against a fixed threshold.
            It saw images from a limited set of generators and can be wrong on others, on edited photos and on heavily compressed images.</p>
        </div>
        <div>
          <h3><span className="step">2</span> Candidate evidence</h3>
          <p>A separate region model scores seven artifact categories and highlights areas on a 14 × 14 grid.
            It does not explain the prediction, and a highlighted area is not a confirmed defect.</p>
        </div>
        <div>
          <h3><span className="step">3</span> Language observation</h3>
          <p>An optional vision-language model can describe the highlighted crop. Its descriptions are often unreliable,
            and it is switched off on this CPU-only deployment.</p>
        </div>
      </div>
      <div className="method-notes">
        <p><b>Not proof of origin.</b> TraceLens is a research prototype. Use its output as one input to a human review, never as a certification.</p>
        <p><b>Your image.</b> The server keeps your upload only while it is being analysed (in memory, or in a temporary
          file for larger uploads, deleted when the request ends) and does not store copies or results.
          Server logs record IP addresses and request times, which are used for rate limiting and operations.</p>
        <p><b>Details.</b> Methods, validation results and limitations are documented in the <a href={REPO} target="_blank" rel="noreferrer">source repository</a>.</p>
      </div>
    </section>
  )
}
