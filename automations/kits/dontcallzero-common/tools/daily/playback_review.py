"""Re-review an existing Chat still for playback. This tool cannot request a new image."""

import argparse
import hashlib
import os
import re
import tempfile

import cinema_reader
import daily
import director
import quality_panel

POLICY = "dcz-playback-v1"
SCOPE_REVISION = 2


def digest_brief(text, refs):
    parts = [hashlib.sha256(text.encode("utf-8")).hexdigest(), *(daily.sha(file) for file in refs)]
    return hashlib.sha256("".join(parts).encode()).hexdigest()


def original_brief(brief, canonical, refs, old, candidate):
    text = brief.read_text(encoding="utf-8")
    current = digest_brief(text, refs)
    if current == old["brief"]:
        return None
    revision = brief.with_name(f"{brief.stem}-{old['brief'][:12]}.json")
    if revision.resolve() != revision or not revision.is_file() or revision.stat().st_size > 32768:
        raise daily.Waiting("The references or brief were revised after this image")
    previous = daily.read(revision)
    saved = previous.get("prompt")
    if (previous.get("review") != old or not isinstance(saved, str)
            or not saved.startswith(canonical.rstrip()) or digest_brief(saved, refs) != old["brief"]):
        raise daily.Waiting("Could not verify the earlier brief and unchanged references")
    # A later direction can already have been staged. This is safe only while
    # that request has never entered the attachment/send path.
    for path in candidate.parent.glob(f"{current[:12]}-*"):
        if (path.suffix == ".png" or path.name.endswith(".inputs.json")
                or re.fullmatch(r"[a-f0-9]{12}-[123]\.json", path.name)):
            raise daily.Waiting("The revised prompt already entered the image pipeline")
    if any(path.stat().st_mtime_ns > candidate.stat().st_mtime_ns
           for path in candidate.parent.glob("*.png")):
        raise daily.Waiting("There is a newer Chat image for this shot")
    return brief, text, saved


def restore_brief(state, archive):
    if state is None:
        return
    brief, newer, original = state
    if brief.read_text(encoding="utf-8") != newer or archive.resolve() != archive:
        raise daily.Waiting("The current brief changed before restoration")
    if archive.is_file() and daily.read(archive).get("unsent_brief") != newer:
        raise daily.Waiting("Another revision is already archived")
    if not archive.is_file():
        daily.write(archive, {"unsent_brief": newer, "retained_at": daily.now().isoformat()})
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=brief.parent, delete=False) as handle:
        handle.write(original)
    os.replace(handle.name, brief)


def reviewed_files(ep, name):
    """Return original bytes and immutable evidence for the latest rejected take."""
    if not daily.SAFE_SHOT.fullmatch(name):
        raise daily.Waiting("Expected a numeric shot identifier")
    ledger = ep / "production/images"
    live = ledger / (name + ".json")
    if live.is_symlink() or not live.is_file():
        raise daily.Waiting("Missing latest verdict")
    old = daily.read(live)
    digest, attempt = old.get("brief"), old.get("attempt")
    if (old.get("ok") is not False or old.get("reassessment") or old.get("dimensions")
            or old.get("surface_edit") or old.get("selected_file_index") not in (None, 1)
            or not re.fullmatch(r"[a-f0-9]{64}", str(digest))
            or type(attempt) is not int or attempt not in (1, 2, 3)
            or old.get("engine") != "chatgpt-web/chat" or old.get("fallback")
            or old.get("model_policy") != "dcz-chat-instant-v1"
            or old.get("cinema", {}).get("cohort") != "dcz-board-chat-v1"):
        raise daily.Waiting("Take already accepted or not eligible for playback review")
    stem = f"{digest[:12]}-{attempt}"
    folder = ledger / name
    candidate = folder / (stem + ".png")
    request = folder / (stem + ".txt")
    source = candidate.with_suffix(".json")
    original_review = ledger / "reviews" / name / (stem + ".json")
    lock_path = director.locked(ep, name)
    inputs = (candidate, request, source, original_review, lock_path)
    if not all(path.is_file() and path.resolve() == path for path in inputs):
        raise daily.Waiting("Incomplete original image evidence")
    provenance = daily.read(source)
    if (daily.read(original_review) != old or not daily.pinned(candidate, old, "sha256")
            or not daily.pinned(lock_path, old, "direction")
            or not all(old.get(key) == value for key, value in provenance.items())):
        raise daily.Waiting("Original image, verdict or direction changed")
    daily.verify_focus_chain(request, old)
    locked = daily.read(lock_path)
    payload = director.resolve(ep, locked["original"], old)
    refs = daily.refs_for(payload, ep)
    brief = daily.path_in(ep, payload["prompt"])
    if payload["anchors"] != old["anchors"]:
        raise daily.Waiting("The continuity references were revised after this image")
    restore = original_brief(brief, locked["canonical"], refs, old, candidate)
    return live, old, candidate, original_review, lock_path, payload, refs, restore


def inspect(ep, shot, candidate, refs, old):
    """Both reviewers use the normal locked brief and are blind to old votes."""
    previous = {"attempt": old["attempt"] - 1, "ok": False}
    first = daily.review_image(ep, shot, candidate, refs, previous)
    return quality_panel.second_review(ep, shot, candidate, refs, previous, first, cinema_reader.invoke)


def recheck(ep, name):
    """Only call under the normal episode image lock."""
    live, old, candidate, prior, lock, shot, refs, restore = reviewed_files(ep, name)
    scope=3 if ep.name=='ep02-long' and name=='L025' else SCOPE_REVISION
    evidence = dict(shot=name, candidate=daily.sha(candidate), review_hash=daily.sha(prior),
                    direction=daily.sha(lock), brief=old["brief"], policy=POLICY, scope=scope)
    book = ep / "production/director"
    run = book / "playback_reviews" / f"{name}-{prior.stem}.r{scope}.json"
    if run.resolve() != run:
        raise daily.Waiting("Unexpected playback review path")
    data = daily.read(run, {})
    if not data:
        decision = inspect(ep, shot, candidate, refs, old)
        decision.update(reviewed_at=daily.now().isoformat(), subtitle_intrusion=bool(decision.get("subtitle_intrusion")),
                        review_policy=POLICY)
        data = {"evidence": evidence, "decision": decision}
        daily.write(run, data)
    if data["evidence"] != evidence or data["decision"].get("review_policy") != POLICY:
        raise daily.Waiting("Playback review does not match the current take")
    decision = data["decision"]
    if decision.get("ok") is not True:
        return decision
    current = reviewed_files(ep, name)
    if (current[1] != old or current[-1] != restore or not daily.pinned(candidate, evidence, "candidate")
            or not daily.pinned(prior, evidence, "review_hash")):
        raise daily.Waiting("Original evidence changed during playback review")
    panel = decision.get("panel") or {}
    if panel.get("status") != "agreed" or panel.get("second", {}).get("confident") is not True:
        raise daily.Waiting("Playback approval requires agreement between both reviewers")
    proof = book / "reassessments" / (name + "-" + prior.name)
    if proof.resolve() != proof or (proof.is_file() and daily.read(proof) != data):
        raise daily.Waiting("Existing reassessment evidence differs")
    if not proof.exists():
        daily.write(proof, data)
    row = {**old, **decision, "reassessment": dict(file=str(proof.relative_to(ep)),
           prior=str(prior.relative_to(ep)), sha256=daily.sha(proof), original_sha256=evidence["review_hash"])}
    if not daily.approved_chat(row) or row["attempt"] != old["attempt"]:
        raise daily.Waiting("Playback approval failed provenance validation")
    from reference_bank import _review
    _review(ep, name, prior, row)
    pic = ep / "pics" / (name + ".png")
    pic.parent.mkdir(exist_ok=True)
    if pic.is_symlink() or (pic.exists() and not daily.pinned(pic, evidence, "candidate")):
        raise daily.Waiting("An unrelated accepted picture already exists")
    restore_brief(restore, run.with_suffix(".unsent-brief.json"))
    if not pic.exists():
        os.link(candidate, pic)
    if not daily.pinned(pic, evidence, "candidate"):
        raise daily.Waiting("Accepted image bytes changed")
    daily.write(live, row)
    return decision


def main():
    import advance
    import production
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shots", nargs="+")
    parser.add_argument("--ahead", action="store_true")
    args = parser.parse_args()
    active = production.active_episode()
    # Existing anchored stills can be reviewed and linked in place. The
    # disk budget for starting new lookahead generation remains in future().
    episode = advance.successor(active) if args.ahead else active
    with advance.lock(episode, "images"):
        if args.ahead:
            if not advance.before_ballot(episode):
                raise daily.Waiting("The next episode has left vote-neutral preparation")
            choices = {shot["id"] for shot in advance.eligible(episode, advance.checked(episode))}
            if not set(args.shots) <= choices:
                raise daily.Waiting("Every future shot needs an approved vote-neutral storyboard")
        for name in dict.fromkeys(args.shots):
            try:
                result = recheck(episode, name)
                failed = ",".join(key for key, value in result["checks"].items() if not value)
                print(name, "approved" if result["ok"] else "needs new take", failed, flush=True)
                notes = result.get("panel", {})
                for vote in (notes.get("first"), notes.get("second")):
                    if vote:
                        print(name, vote.get("notes", "")[:300], vote.get("optional_polish", "")[:150], flush=True)
            except daily.Waiting as exc:
                print(name, str(exc), flush=True)
        if args.ahead:
            from cinema_memory import collect
            collect(episode)
        else:
            daily.progress(episode)


if __name__ == "__main__":
    main()
