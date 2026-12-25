import rounds from '../../../reports/rounds.json'

// The locked test of real Indian messages: scored once, after the model was chosen.
const { test_messages: messages, test_scams: scams, test } = rounds
const { missed, false_alarms: falseAlarms } = test.after.caution
const caught = scams - missed
const genuine = messages - scams

// One mark per message in the test: inked if the checker got it right.
export default function TrackRecord() {
  return (
    <section className="record" aria-labelledby="record">
      <h2 id="record">
        <span className="big">{caught}</span>
        <span>of {scams} real Indian scam messages caught</span>
      </h2>
      <div className="tally">
        <p>Scam messages</p>
        <div className="ads" role="img" aria-label={`${scams} scam messages: ${caught} caught, ${missed} missed`}>
          {Array.from({ length: scams }, (_, i) => <i key={i} className={i < caught ? undefined : 'missed'} />)}
        </div>
        <p>Genuine messages</p>
        <div className="ads" role="img" aria-label={`${genuine} genuine messages: ${genuine - falseAlarms} cleared, ${falseAlarms} wrongly warned about`}>
          {Array.from({ length: genuine }, (_, i) => <i key={i} className={i < genuine - falseAlarms ? 'clear' : 'false-alarm'} />)}
        </div>
      </div>
      <div className="record-notes">
        <p>Each mark is one real message that people posted on complaint sites, news and fact-check pages, or that Indian employers and colleges sent. They were kept aside and checked once, after training.</p>
        <p>It wrongly warned about {falseAlarms} of {genuine} genuine messages. A false alarm costs you a phone call. A missed scam costs you money.</p>
        <p>{messages} messages is a small test, so treat it as a second opinion.</p>
      </div>
    </section>
  )
}
