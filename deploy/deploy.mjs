import fs from 'node:fs';
import { createClient, createAccount, chains } from 'genlayer-js';

// Deploys SaksiAI to GenLayer Studionet (chain 61999).
// Wallet file path via WALLET_FILE env; never print the key.
const walletPath = process.env.WALLET_FILE;
if (!walletPath) throw new Error('Set WALLET_FILE to a JSON file with privateKey/address');
const wallet = JSON.parse(fs.readFileSync(walletPath, 'utf8'));
const account = createAccount(wallet.privateKey);
if (account.address.toLowerCase() !== wallet.address.toLowerCase()) throw new Error('wallet mismatch');
const client = createClient({ chain: chains.studionet, account });
const code = new Uint8Array(fs.readFileSync(new URL('../contracts/saksiai.py', import.meta.url)));
console.log('deployer', account.address, 'chain', chains.studionet.id);
const est = await client.estimateTransactionFees();
console.log('feeValue', est.feeValue.toString());
const hash = await client.deployContract({ code, args: [], fees: { distribution: est.distribution, feeValue: est.feeValue } });
console.log('DEPLOY_TX', hash);
const receipt = await client.waitForTransactionReceipt({ hash, status: 'ACCEPTED', retries: 200, interval: 3000 });
console.log('status', receipt.statusName || receipt.status);
const addr = receipt.txDataDecoded?.contractAddress || receipt.data?.contract_address;
console.log('CONTRACT_ADDRESS', addr);
fs.writeFileSync(new URL('./deployment.json', import.meta.url), JSON.stringify({ chain: chains.studionet.id, deployTx: hash, contractAddress: addr, deployer: account.address }, null, 2));
