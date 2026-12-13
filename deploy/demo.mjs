import fs from 'node:fs';
import { createClient, createAccount, chains } from 'genlayer-js';

// Demo: file a case with public evidence, resolve it, read the verdict.
const wallet = JSON.parse(fs.readFileSync(process.env.WALLET_FILE, 'utf8'));
const account = createAccount(wallet.privateKey);
const client = createClient({ chain: chains.studionet, account });
const dep = JSON.parse(fs.readFileSync(new URL('./deployment.json', import.meta.url), 'utf8'));
const address = dep.contractAddress;

async function write(functionName, args) {
  const call = { address, functionName, args, value: 0n };
  const est = await client.estimateTransactionFeesForWrite(call);
  const hash = await client.writeContract({ ...call, fees: { distribution: est.distribution, feeValue: est.feeValue } });
  console.log(functionName, 'TX', hash);
  const receipt = await client.waitForTransactionReceipt({ hash, status: 'ACCEPTED', retries: 200, interval: 3000 });
  console.log(functionName, 'status', receipt.statusName || receipt.status);
  return receipt;
}

await write('create_case', [
  'Toko Berkah (respondent demo)',
  'Paid invoice, goods never shipped',
  'I paid Rp450.000 for 10kg rice on 10 Dec. The seller confirmed payment in chat but never shipped and stopped replying. Evidence page shows the payment confirmation.',
  'https://example.com/',
  450000n,
]);
const count = await client.readContract({ address, functionName: 'get_case_count', args: [] });
console.log('case_count', count.toString());
await write('resolve_case', [count]);
const verdict = await client.readContract({ address, functionName: 'get_case', args: [count] });
console.log('CASE', JSON.stringify(verdict, null, 2));
fs.writeFileSync(new URL('./demo-result.json', import.meta.url), JSON.stringify(verdict, null, 2));
