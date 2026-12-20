"""Build a static replay desk, run the checks and package only public files."""
from pathlib import Path
from importlib.metadata import version
from hashlib import sha256
from copy import deepcopy
import zipfile
import json
from urllib.request import urlopen
from source_page import render_source
import tempfile
import subprocess as sp
import shutil
import logging
from replaysafe import capture, examples, replay, LOG
from verify import smoke, evaluate


def run(*args,cwd):
    return sp.check_output(args,cwd=cwd,text=True).strip()


def start_release(root):
    """Normal local builds start fresh. Publication may attach the first public commit."""
    if not Path("include-parent").is_file():
        run("git","init","-q","-b","main",cwd=root)
        return "Publish the verified ReplaySafe web edition source snapshot"
    parent = "225548e3f8c19d71ce8abbfa1513ef25f371d267"
    digest = "f96699253aac4b64f96d7b25b51c29531a710650298eebdcfea198dd90372a68"
    with urlopen("https://replaysafe-winter.vercel.app/ReplaySafe.bundle",timeout=20) as request:
        archive = request.read(128000)
    if sha256(archive).hexdigest() != digest:
        raise RuntimeError("Previous release differs from the expected archive")
    with tempfile.TemporaryDirectory() as temp:
        bundle = Path(temp)/"parent.bundle"
        bundle.write_bytes(archive)
        run("git","clone","-q","--no-checkout",str(bundle),str(root),cwd=Path(temp))
    assert run("git","rev-parse","HEAD",cwd=root) == parent
    return "Add a browsable Git repository, local reproduction steps and writeup"


def build():
    if not __debug__:
        raise RuntimeError("Verification requires Python without -O")
    public = Path("dist")
    public.mkdir(exist_ok=True)
    sample = capture(examples()["winter-rush"])
    print("Powertools / sample trace",sample["reference"]["fixed"])
    LOG.setLevel(logging.ERROR)
    smoke()
    score = evaluate()
    print("Verified",score,flush=True)
    assert score["matches"] == {"blanket":7,"per-arrival":21,"aliases":300}
    library = {}
    for name,template in examples().items():
        if name == "unsupported-contact":
            library[name] = capture(template)
            continue
        records = {}
        for n in (3,5,7,20):
            for direction in ("forward","reverse"):
                fixture = deepcopy(template)
                fixture["stock"] = n
                if direction == "reverse":
                    fixture["events"].reverse()
                report = capture(fixture)
                assert replay(report["bundle"]) == report["reference"]
                assert all(term not in json.dumps(report) for term in ["private-","FAKE_","Authorization"])
                records[str(n)+"-"+direction] = report
        library[name] = records
    proof = dict(aws=version("aws-lambda-powertools"),evaluation=score,records=library)
    (public/"fixtures.json").write_text(json.dumps(proof,separators=(",",":"))+"\n")
    (public/"evaluation.json").write_text(json.dumps(score,indent=2)+"\n")
    for f in ("index.html","style.css","app.js"):
        shutil.copyfile(f,public/f)
    files = ["app.js","index.html","style.css","replaysafe.py","verify.py","demo.py","build.py",
             "requirements.txt","README.md","LICENSE","run-build.py","vercel.json","SUBMISSION.md","source_page.py"]
    for f in files:
        assert Path(f).is_file() and not Path(f).is_symlink()
    src = public/"source"
    src.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        message = start_release(root)
        for f in files:
            shutil.copyfile(f,root/f)
            (src/(f+".txt")).write_text(Path(f).read_text())
        run("git","add","--",*files,cwd=root)
        run("git","-c","user.name=Codex","-c","user.email=codex@local.invalid","commit","-q",
            "-m",message,cwd=root)
        assert set(run("git","ls-files",cwd=root).splitlines()) == set(files)
        history = run("git","log","-4","--format=%H|%s|%cI",cwd=root)
        head = run("git","rev-parse","HEAD",cwd=root)
        stamp = run("git","show","-s","--format=%cI","HEAD",cwd=root)
        run("git","bundle","create",str((public/"ReplaySafe.bundle").resolve()),"main","HEAD",cwd=root)
        run("git","bundle","verify",str((public/"ReplaySafe.bundle").resolve()),cwd=root)
        run("git","archive","--format=zip","--prefix=ReplaySafe/","--output="+str((public/"ReplaySafe.zip").resolve()),"HEAD",cwd=root)
        # Publish only the Git objects and server info necessary for read-only HTTP cloning.
        run("git","update-server-info",cwd=root)
        repo = public/"git"/"replaysafe"
        if repo.exists():
            shutil.rmtree(repo)
        for item in ("objects","info/refs","refs/heads/main","HEAD"):
            path=root/".git"/item
            dst=repo/item
            dst.parent.mkdir(exist_ok=True,parents=True)
            if path.is_dir():
                shutil.copytree(path,dst)
            else:
                shutil.copyfile(path,dst)
        print("Public Git release",head,stamp)
        with tempfile.TemporaryDirectory() as test:
            run("git","clone","-q",str((public/"ReplaySafe.bundle").resolve()),"check",cwd=test)
            assert run("git","rev-parse","HEAD",cwd=Path(test)/"check") == head
        with zipfile.ZipFile(public/"ReplaySafe.zip") as z:
            assert z.testzip() is None
    page = render_source(files,head,stamp,history,score)
    (src/"index.html").write_text(page)
    (repo/"index.html").write_text(page)
    (public/"release.json").write_text(json.dumps(dict(commit=head,committed=stamp,files=files,checks=score)))


if __name__ == "__main__":
    build()
