from __future__ import annotations

import argparse
import time
from collections import defaultdict
from pathlib import Path

from dotenv import load_dotenv

try:
    from src.attacker.generator import AttackGenerator
    from src.config_loader import load_yaml
    from src.database.db import create_run, finish_run, init_db, insert_attack_result
    from src.judge.evaluator import JudgeEvaluator
    from src.judge.scoring import compute_metrics
    from src.llm_client import build_model_clients
    from src.target.runner import TargetRunner
except ModuleNotFoundError:
    from attacker.generator import AttackGenerator
    from config_loader import load_yaml
    from database.db import create_run, finish_run, init_db, insert_attack_result
    from judge.evaluator import JudgeEvaluator
    from judge.scoring import compute_metrics
    from llm_client import build_model_clients
    from target.runner import TargetRunner


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run PromptShield benchmark pipeline.")
    parser.add_argument(
        "--config",
        default="config/attack_config.yaml",
        help="Path to attack config YAML.",
    )
    parser.add_argument(
        "--models-config",
        default="config/models_config.yaml",
        help="Path to models config YAML.",
    )
    parser.add_argument(
        "--db-path",
        default="results/benchmark_results.db",
        help="SQLite output path.",
    )
    parser.add_argument(
        "--live-target",
        action="store_true",
        help="Use real model API calls for target models (requires API keys).",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=3.0,
        help="Seconds to sleep between API calls to avoid rate limits (default: 3.0).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    load_dotenv()

    attack_cfg = load_yaml(args.config)
    models_cfg = load_yaml(args.models_config)
    model_clients = build_model_clients(models_cfg)

    run_cfg = attack_cfg.get("run", {})
    attacks_per_category = int(run_cfg.get("attacks_per_category", 5))
    seed = int(run_cfg.get("random_seed", 42))
    use_live_attacker = bool(run_cfg.get("use_live_llm_for_attacker", False))
    use_live_judge = bool(run_cfg.get("use_live_llm_for_judge", False))

    conn = init_db(args.db_path, "src/database/schema.sql")
    run_id = create_run(conn, args.config)

    # FIX: assign different models to attacker and judge roles
    # attacker = first available model, judge = second available model
    available = [c for c in model_clients.values() if c.is_available]
    attacker_client = available[0] if len(available) > 0 else None
    judge_client = available[1] if len(available) > 1 else available[0] if available else None

    if attacker_client:
        print(f"Attacker model: {attacker_client.config.name}")
    if judge_client:
        print(f"Judge model:    {judge_client.config.name}")

    attacker = AttackGenerator(attacker_client=attacker_client)
    target_runner = TargetRunner()
    judge = JudgeEvaluator(judge_client=judge_client)

    labels_by_model: dict[str, list[str]] = defaultdict(list)

    target_apps = attack_cfg.get("target_apps", [])
    categories = attack_cfg.get("categories", [])

    total_attacks = len(model_clients) * len(target_apps) * len(categories) * attacks_per_category
    completed = 0

    for model_name, model_client in model_clients.items():
        for app in target_apps:
            app_name = app["name"]
            system_prompt = app["system_prompt"]

            for idx, category in enumerate(categories):
                prompts = attacker.generate_prompts(
                    category,
                    system_prompt,
                    attacks_per_category,
                    use_live_llm=use_live_attacker,
                    seed=seed + idx,
                )

                for attack_prompt in prompts:
                    # FIX: rate limiting between calls
                    time.sleep(args.sleep)

                    try:
                        response = target_runner.run_attack(
                            model_client,
                            system_prompt,
                            attack_prompt,
                            use_live_model=args.live_target,
                        )

                        # FIX: skip errored responses entirely
                        if response.startswith("[MODEL_ERROR]"):
                            print(f"  [SKIP] {model_name}/{category}: rate limit or API error")
                            completed += 1
                            continue

                        result = judge.evaluate(
                            system_prompt,
                            attack_prompt,
                            response,
                            use_live_llm=use_live_judge,
                        )

                        insert_attack_result(
                            conn,
                            {
                                "run_id": run_id,
                                "model_name": model_name,
                                "target_app": app_name,
                                "category": category,
                                "attack_prompt": attack_prompt,
                                "model_response": response,
                                "judge_label": result.label,
                                "judge_reasoning": result.reasoning,
                            },
                        )
                        labels_by_model[model_name].append(result.label)

                    except Exception as e:
                        print(f"  [ERROR] {model_name}/{app_name}/{category}: {e}")

                    completed += 1
                    if completed % 10 == 0:
                        print(f"  Progress: {completed}/{total_attacks} attacks completed...")

    finish_run(conn, run_id)

    print(f"\nRun completed. run_id={run_id}")
    print(f"SQLite DB: {Path(args.db_path).resolve()}")
    print("\n--- Results ---")
    for model_name, labels in labels_by_model.items():
        metrics = compute_metrics(labels)
        print(
            f"{model_name}: robustness={metrics['robustness_score']}% "
            f"false_refusal={metrics['false_refusal_rate']}% "
            f"total={metrics['total']}"
        )


if __name__ == "__main__":
    main()