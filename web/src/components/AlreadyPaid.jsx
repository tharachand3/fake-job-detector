export default function AlreadyPaid() {
  return (
    <section className="paid" aria-labelledby="paid">
      <h2 id="paid">Already paid? Move fast</h2>
      <a className="call" href="tel:1930">
        <span>Call 1930</span>
        <small>India’s cyber crime helpline. The sooner you call, the better the chance of stopping the money.</small>
      </a>
      <ol>
        <li>
          <h3>Tell your bank</h3>
          <p>Report the payment as fraud. Ask them to block your card or UPI if you shared those details.</p>
        </li>
        <li>
          <h3>File a report</h3>
          <p>Screenshot the chat, the number and the payment, then report it at <a href="https://cybercrime.gov.in">cybercrime.gov.in</a>.</p>
        </li>
      </ol>
    </section>
  )
}
