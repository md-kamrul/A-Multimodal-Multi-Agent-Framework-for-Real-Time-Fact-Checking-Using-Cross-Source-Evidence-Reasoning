import logging
from typing import Dict, Any

from backend.config import Settings
from backend.models.schemas import (
    WebResearchResult,
    EvidenceVerificationResult,
    EvidenceGraph,
    EvidenceNode,
    EvidenceRelation,
)

logger = logging.getLogger(__name__)


def build_evidence_graph(
    research_results: list[WebResearchResult],
    evidence_results: list[EvidenceVerificationResult]
) -> EvidenceGraph:
    """Build an EvidenceGraph from research and evidence verification results."""
    graph = EvidenceGraph()
    
    # Create lookup map for source data from research results
    source_lookup = {}
    for research in research_results:
        for source in research.sources:
            source_lookup[(research.claim_id, source.url)] = source
            
    # Add nodes based on evidence assessments
    for evidence in evidence_results:
        claim_id = evidence.claim_id
        for assessment in evidence.evidence_assessments:
            # Get original source data if available
            source = source_lookup.get((claim_id, assessment.source_url))
            
            node = EvidenceNode(
                claim_id=claim_id,
                source_url=assessment.source_url,
                source_title=assessment.source_title,
                source_tier=source.source_tier if source else 5,
                credibility_score=source.credibility_score if source else 0.2,
                relation=assessment.relation,
                strength=assessment.strength,
                is_independent=assessment.is_independent_source,
                snippet=source.snippet if source else "",
            )
            graph.nodes.append(node)
            
    return graph


def compute_evidence_strength(graph: EvidenceGraph, claim_id: str, settings: Settings) -> float:
    """
    Compute aggregate evidence strength for a claim.
    Weighted by source credibility and individual evidence strength.
    """
    nodes = graph.get_nodes_for_claim(claim_id)
    if not nodes:
        return 0.0
        
    total_weight = 0.0
    weighted_strength = 0.0
    
    for node in nodes:
        # Ignore irrelevant or insufficient evidence in strength calculation
        if node.relation in (EvidenceRelation.IRRELEVANT, EvidenceRelation.INSUFFICIENT):
            continue
            
        # If contradictory, the strength of the claim itself is negatively impacted,
        # but the prompt implies this calculates strength of evidence *supporting* the claim, 
        # or overall magnitude. Assuming it calculates support strength:
        if node.relation == EvidenceRelation.CONTRADICTS:
            support_val = -node.strength
        else:
            support_val = node.strength
            
        weight = node.credibility_score
        weighted_strength += support_val * weight
        total_weight += weight
        
    if total_weight == 0.0:
        return 0.0
        
    # Normalize to 0.0 - 1.0 (assuming negative means completely false, clamped to 0)
    final_strength = weighted_strength / total_weight
    return max(0.0, min(1.0, final_strength))


def compute_cross_source_consistency(graph: EvidenceGraph, claim_id: str) -> float:
    """
    Compute cross-source consistency score for a claim.
    Returns a score between 0.0 and 1.0 based on agreement between independent sources.
    """
    nodes = [n for n in graph.get_nodes_for_claim(claim_id) if n.is_independent]
    
    # Filter out irrelevant/insufficient
    relevant_nodes = [n for n in nodes if n.relation not in (EvidenceRelation.IRRELEVANT, EvidenceRelation.INSUFFICIENT)]
    
    if not relevant_nodes:
        return 0.0
        
    total_weight = 0.0
    agreement_weight = 0.0
    
    # Find the dominant side (supports vs contradicts)
    supporting_weight = sum(n.credibility_score for n in relevant_nodes if n.relation in (EvidenceRelation.SUPPORTS, EvidenceRelation.PARTIALLY_SUPPORTS))
    contradicting_weight = sum(n.credibility_score for n in relevant_nodes if n.relation == EvidenceRelation.CONTRADICTS)
    
    is_supporting = supporting_weight >= contradicting_weight
    
    for node in relevant_nodes:
        total_weight += node.credibility_score
        
        # Check if node agrees with the dominant side
        node_supports = node.relation in (EvidenceRelation.SUPPORTS, EvidenceRelation.PARTIALLY_SUPPORTS)
        if node_supports == is_supporting:
            agreement_weight += node.credibility_score
            
    if total_weight == 0.0:
        return 1.0
        
    return agreement_weight / total_weight


def get_claim_summary(graph: EvidenceGraph, claim_id: str) -> Dict[str, Any]:
    """Generate a summary of evidence for a specific claim."""
    nodes = graph.get_nodes_for_claim(claim_id)
    supporting = graph.get_supporting(claim_id)
    contradicting = graph.get_contradicting(claim_id)
    independent_count = graph.get_independent_count(claim_id)
    
    return {
        "claim_id": claim_id,
        "total_sources": len(nodes),
        "supporting_sources": len(supporting),
        "contradicting_sources": len(contradicting),
        "independent_sources": independent_count,
        "sources": [
            {
                "url": n.source_url,
                "title": n.source_title,
                "relation": n.relation.value,
                "strength": n.strength,
                "credibility": n.credibility_score,
                "tier": n.source_tier
            }
            for n in nodes
        ]
    }
