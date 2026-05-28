from __future__ import annotations

import networkx as nx


def build_claim_graph(claims, providers_by_id=None, text_similarity_pairs=None):
    providers_by_id = providers_by_id or {}
    text_similarity_pairs = text_similarity_pairs or []
    graph = nx.Graph()

    for claim in claims:
        claim_node = f"siniestro:{claim.id_siniestro}"
        graph.add_node(claim_node, kind="siniestro", id=claim.id_siniestro)

        links = [
            ("asegurado", claim.id_asegurado, "participa_en_siniestro"),
            ("vehiculo", claim.id_vehiculo, "participa_en_siniestro"),
            ("proveedor", claim.id_proveedor, "usa_proveedor"),
            ("conductor", claim.id_conductor, "comparte_conductor"),
        ]
        for kind, entity_id, relation in links:
            if not entity_id:
                continue
            node = f"{kind}:{entity_id}"
            graph.add_node(node, kind=kind, id=entity_id)
            graph.add_edge(claim_node, node, relation=relation)

        provider = providers_by_id.get(claim.id_proveedor)
        if provider and provider.lista_restrictiva:
            graph.nodes[f"proveedor:{claim.id_proveedor}"]["lista_restrictiva"] = True

    for source_id, target_id, similarity in text_similarity_pairs:
        source = f"siniestro:{source_id}"
        target = f"siniestro:{target_id}"
        if source in graph and target in graph:
            graph.add_edge(source, target, relation="narrativa_similar", similarity=similarity)

    return graph


def graph_risk_scores(claims, providers_by_id=None, text_similarity_pairs=None):
    if not claims:
        return {"scores_by_claim": {}, "findings_by_claim": {}, "summary": {}}

    graph = build_claim_graph(claims, providers_by_id, text_similarity_pairs)
    centrality = nx.degree_centrality(graph) if graph.number_of_nodes() else {}
    communities = list(nx.connected_components(graph))
    community_size_by_node = {}
    for community in communities:
        for node in community:
            community_size_by_node[node] = len(community)

    scores_by_claim = {}
    findings_by_claim = {}

    for claim in claims:
        claim_node = f"siniestro:{claim.id_siniestro}"
        neighbor_nodes = list(graph.neighbors(claim_node)) if claim_node in graph else []
        provider_node = f"proveedor:{claim.id_proveedor}" if claim.id_proveedor else None
        conductor_node = f"conductor:{claim.id_conductor}" if claim.id_conductor else None
        vehicle_node = f"vehiculo:{claim.id_vehiculo}" if claim.id_vehiculo else None

        provider_degree = graph.degree(provider_node) if provider_node in graph else 0
        conductor_degree = graph.degree(conductor_node) if conductor_node in graph else 0
        vehicle_degree = graph.degree(vehicle_node) if vehicle_node in graph else 0
        community_size = community_size_by_node.get(claim_node, 1)

        score = min(
            100,
            provider_degree * 8
            + conductor_degree * 6
            + vehicle_degree * 5
            + max(0, community_size - 4) * 4
            + centrality.get(claim_node, 0) * 100,
        )

        findings = []
        if provider_degree >= 8:
            findings.append(f"Proveedor conectado a {provider_degree} siniestros.")
        if conductor_degree >= 4:
            findings.append(f"Conductor conectado a {conductor_degree} siniestros.")
        if vehicle_degree >= 3:
            findings.append(f"Vehiculo conectado a {vehicle_degree} siniestros.")
        if community_size >= 8:
            findings.append(f"Pertenece a un cluster relacional de {community_size} nodos.")
        for neighbor in neighbor_nodes:
            edge = graph.get_edge_data(claim_node, neighbor) or {}
            if edge.get("relation") == "narrativa_similar":
                findings.append("Comparte narrativa similar con otro siniestro.")

        scores_by_claim[claim.id_siniestro] = round(score, 2)
        findings_by_claim[claim.id_siniestro] = findings

    return {
        "scores_by_claim": scores_by_claim,
        "findings_by_claim": findings_by_claim,
        "summary": {
            "nodes": graph.number_of_nodes(),
            "edges": graph.number_of_edges(),
            "communities": len(communities),
            "top_central_nodes": sorted(
                [
                    {"node": node, "centrality": round(value, 4)}
                    for node, value in centrality.items()
                ],
                key=lambda item: item["centrality"],
                reverse=True,
            )[:10],
        },
    }
