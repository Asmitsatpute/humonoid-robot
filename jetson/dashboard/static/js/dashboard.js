const rightArm = document.getElementById("rightArm");
const leftArm = document.getElementById("leftArm");
const freeChannels = document.getElementById("freeChannels");

function jointCard(j) {
    return `
        <div class="joint">
            <div class="joint-title">
                <span class="joint-name">${j.name}</span>
                <span class="channel">CH${j.channel}</span>
            </div>

            <input type="range" min="0" max="180" value="90"
                   id="s${j.channel}"
                   oninput="document.getElementById('v${j.channel}').innerText=this.value">

            <div class="angle-row">
                <span>Current: <b id="c${j.channel}">90</b>°</span>
                <span>Target: <b id="t${j.channel}">90</b>°</span>
                <span>Set: <b id="v${j.channel}">90</b>°</span>
            </div>

            <button onclick="moveServo(${j.channel})">MOVE</button>
        </div>
    `;
}

joints.forEach(j => {
    if (j.group === "right") rightArm.innerHTML += jointCard(j);
    if (j.group === "left") leftArm.innerHTML += jointCard(j);
});

freeChannels.classList.add("free-grid");

joints.forEach(j => {
    if (j.group === "free") freeChannels.innerHTML += jointCard(j);
});

function log(text) {
    const c = document.getElementById("console");
    c.textContent += text + "\n";
    c.scrollTop = c.scrollHeight;
}

function sendCmd(cmd) {
    log("> " + cmd);

    return fetch("/cmd", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({cmd: cmd})
    })
    .then(r => r.json())
    .then(data => {
        log(data.reply);
        return data.reply;
    });
}

function moveServo(ch) {
    const val = document.getElementById("s" + ch).value;
    sendCmd(`m ${ch} ${val}`);
}

function savePose() {
    const pose = document.getElementById("pose").value;

    fetch("/save_pose", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({pose: pose})
    })
    .then(r => r.json())
    .then(data => {
        log(data.reply);
        loadPoses();
    });
}

function playPose() {
    const pose = document.getElementById("pose").value;

    fetch("/play_pose", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({pose: pose})
    })
    .then(r => r.json())
    .then(data => log(data.reply));
}

function loadPoses() {
    fetch("/poses")
    .then(r => r.json())
    .then(data => {
        document.getElementById("poseBox").textContent =
            JSON.stringify(data, null, 2);
    });
}

function updateStatus() {
    fetch("/status")
    .then(r => r.json())
    .then(data => {
        if (!data.angles) return;

        Object.keys(data.angles).forEach(ch => {
            const cur = document.getElementById("c" + ch);
            const tgt = document.getElementById("t" + ch);

            if (cur) cur.innerText = data.angles[ch].current;
            if (tgt) tgt.innerText = data.angles[ch].target;
        });
    })
    .catch(() => {});
}

function allHome() {
    joints.forEach(j => {
        const s = document.getElementById("s" + j.channel);
        const v = document.getElementById("v" + j.channel);

        if (s) s.value = 90;
        if (v) v.innerText = 90;

        sendCmd(`m ${j.channel} 90`);
    });
}

loadPoses();
setInterval(updateStatus, 1000);
