"""Export one measured top-one run and BEIR judgments for trec_eval -c."""
import argparse
import csv
from pathlib import Path


def identifier(value):
    if not value or any(char.isspace() for char in value):
        raise ValueError(f"expected one nonempty identifier, got {value!r}")
    return value


def export(observations, judgments, out, archive_rankers, fallback, depth):
    topics = set()
    qrels = []
    with judgments.open() as source:
        for row in csv.DictReader(source, delimiter="\t"):
            query = identifier(row["query-id"])
            topics.add(query)
            qrels.append(f'{query} 0 {identifier(row["corpus-id"])} {int(row["score"])}\n')
    if not topics:
        raise ValueError("empty judgments")
    winners = {}
    with observations.open() as source:
        for row in csv.DictReader(source, delimiter="\t"):
            if (row["archive_rankers"], row["fallback"], row["depth"]) != (archive_rankers, fallback, depth):
                continue
            query = identifier(row["claim"])
            if query in winners:
                raise ValueError(f"duplicate observation for {query}")
            winners[query] = identifier(row["winner"]) if row["winner"] else None
    if winners.keys() != topics:
        raise ValueError("selected run must cover every judged topic exactly once")
    out.mkdir()
    (out / "qrels.txt").write_text("".join(qrels))
    with (out / "run.txt").open("w") as target:
        for query, doc in sorted(winners.items()):
            if doc is not None:
                target.write(f"{query} Q0 {doc} 1 1 rankfence\n")
    print(f"{len(topics)} judged topics, {sum(v is not None for v in winners.values())} returned documents")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path)
    parser.add_argument("beir_qrels", type=Path)
    parser.add_argument("new_directory", type=Path)
    parser.add_argument("--archive-rankers", choices=["1", "2"], default="1")
    parser.add_argument("--fallback", choices=["fence", "seal", "deferred"], default="fence")
    parser.add_argument("--depth", choices=["0", "1", "8"],
                        help="probe depth (default: 0 for deferred, 8 for fence or seal)")
    args = parser.parse_args()
    if args.depth is None:
        args.depth = "0" if args.fallback == "deferred" else "8"
    elif args.fallback == "deferred" and args.depth != "0":
        parser.error("the deferred configuration uses --depth 0")
    export(args.observations, args.beir_qrels, args.new_directory,
           args.archive_rankers, args.fallback, args.depth)
