# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

import json
from dataclasses import dataclass
from genlayer import *
import genlayer.gl.vm as glvm


@allow_storage
@dataclass
class Case:
    id: u256
    claimant: str
    respondent: str
    title: str
    claim: str
    evidence_url: str
    amount_idr: u256
    status: str
    verdict: str
    reasoning: str
    confidence: u256


class SaksiAI(gl.Contract):
    """On-chain dispute mediator for Indonesian micro-businesses.

    A claimant files a case with a public evidence URL (chat log export,
    invoice page, marketplace listing, delivery proof). Anyone can then
    trigger resolution: validators fetch the evidence page, an LLM weighs
    the claim against the evidence, and Optimistic Democracy consensus
    stores a verdict (claimant / respondent / split / insufficient)
    with reasoning and a confidence score. No funds are custodied;
    the verdict is a public, tamper-evident reference both sides and
    their community can check.
    """

    case_count: u256
    cases: TreeMap[u256, Case]
    wins: TreeMap[Address, u256]

    def __init__(self):
        self.case_count = u256(0)

    @gl.public.write
    def create_case(
        self,
        respondent: str,
        title: str,
        claim: str,
        evidence_url: str,
        amount_idr: u256,
    ) -> u256:
        if len(title) < 5:
            raise Exception("Title too short")
        if len(claim) < 20:
            raise Exception("Claim too short")
        if not evidence_url.startswith("https://"):
            raise Exception("Evidence URL must be https")
        self.case_count += u256(1)
        case_id = self.case_count
        self.cases[case_id] = Case(
            id=case_id,
            claimant=gl.message.sender_address.as_hex,
            respondent=respondent,
            title=title,
            claim=claim,
            evidence_url=evidence_url,
            amount_idr=amount_idr,
            status="open",
            verdict="",
            reasoning="",
            confidence=u256(0),
        )
        return case_id

    def _judge(self, case: Case) -> dict:
        def run() -> str:
            evidence = gl.nondet.web.render(case.evidence_url, mode="text")
            task = f"""
You are a neutral mediator for a small-business dispute in Indonesia.

Case title: {case.title}
Claimant says: {case.claim}
Amount in dispute (IDR): {case.amount_idr}

Public evidence page content:
{evidence[:6000]}

Decide who the evidence supports. Respond only in JSON:
{{
    "verdict": str, // "claimant", "respondent", "split", or "insufficient"
    "confidence": int, // 0-100
    "reasoning": str // one or two sentences, plain language
}}
Output only JSON, no other words or formatting.
"""
            result = gl.nondet.exec_prompt(task, response_format="json")
            if isinstance(result, str):
                result = json.loads(result)
            return {
                "verdict": str(result.get("verdict", "insufficient")),
                "confidence": int(result.get("confidence", 0)),
                "reasoning": str(result.get("reasoning", "")),
            }

        def validator_fn(leader_result) -> bool:
            if not isinstance(leader_result, glvm.Return):
                return False
            mine = run()
            theirs = leader_result.calldata
            return (
                theirs["verdict"] == mine["verdict"]
                and abs(int(theirs["confidence"]) - mine["confidence"]) <= 25
            )

        return glvm.run_nondet_unsafe(run, validator_fn)

    @gl.public.write
    def resolve_case(self, case_id: u256) -> str:
        if case_id not in self.cases:
            raise Exception("Case not found")
        case = self.cases[case_id]
        if case.status != "open":
            raise Exception("Case already resolved")
        outcome = self._judge(case)
        verdict = str(outcome.get("verdict", "insufficient"))
        if verdict not in ("claimant", "respondent", "split", "insufficient"):
            verdict = "insufficient"
        case.verdict = verdict
        case.reasoning = str(outcome.get("reasoning", ""))[:500]
        conf = int(outcome.get("confidence", 0))
        if conf < 0:
            conf = 0
        if conf > 100:
            conf = 100
        case.confidence = u256(conf)
        case.status = "resolved"
        self.cases[case_id] = case
        if verdict == "claimant":
            addr = Address(case.claimant)
            self.wins[addr] = self.wins.get(addr, u256(0)) + u256(1)
        return verdict

    @gl.public.view
    def get_case(self, case_id: u256) -> dict:
        if case_id not in self.cases:
            raise Exception("Case not found")
        c = self.cases[case_id]
        return {
            "id": int(c.id),
            "claimant": c.claimant,
            "respondent": c.respondent,
            "title": c.title,
            "claim": c.claim,
            "evidence_url": c.evidence_url,
            "amount_idr": int(c.amount_idr),
            "status": c.status,
            "verdict": c.verdict,
            "reasoning": c.reasoning,
            "confidence": int(c.confidence),
        }

    @gl.public.view
    def get_case_count(self) -> int:
        return int(self.case_count)

    @gl.public.view
    def get_wins(self, player: str) -> int:
        return int(self.wins.get(Address(player), u256(0)))
