import { REPO_URL } from '../lib/links'

export function MethodNotes() {
  return (
    <section className="method" id="method" aria-labelledby="method-title">
      <h2 id="method-title">How to read the results</h2>
      <div className="method-grid">
        <div>
          <h3><span className="step">1</span> Prediction</h3>
          <p>A DeiT-Tiny classifier, trained on Tiny-GenImage, gives a score and a verdict against a fixed threshold.
            The score is not a calibrated probability, and an image that is not flagged has not been shown to be authentic.
            It saw images from a limited set of generators and can be wrong on others and on edited photos.</p>
          <p>In the project's evaluation on Tiny-GenImage test images, the detector was sensitive to JPEG recompression,
            heavy downscaling and strong blur: recompression reduced detection of generated images, while heavy downscaling
            or blur caused many real photos to be flagged. These findings apply to the evaluated dataset and conditions;
            they are not guarantees about any particular upload.</p>
        </div>
        <div>
          <h3><span className="step">2</span> Candidate evidence</h3>
          <p>A separate region model scores seven artifact categories and highlights coarse candidate regions on a 14 × 14 grid.
            Its outputs are separate model predictions: they do not explain the Stage 1 detector's decision, and a highlighted
            area is not a confirmed defect.</p>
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
        <p><b>Details.</b> Methods, validation results and limitations are documented in the <a href={REPO_URL} target="_blank" rel="noreferrer">source repository</a>.</p>
      </div>
    </section>
  )
}
