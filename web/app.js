const API_BASE = (window.APP_CONFIG?.API_BASE || "").replace(/\/$/, "");

if (!API_BASE) {
    console.error(
        "API_BASE is not configured. Copy config.example.js to config.js and add your deployed API Gateway URL."
    );
}

const fileInput =
  document.getElementById("fileInput");

const selectFileButton =
  document.getElementById("selectFileButton");

const evaluateButton =
  document.getElementById("evaluateButton");

const selectedFile =
  document.getElementById("selectedFile");

const statusBox =
  document.getElementById("statusBox");

const statusTitle =
  document.getElementById("statusTitle");

const statusMessage =
  document.getElementById("statusMessage");

const errorBox =
  document.getElementById("errorBox");

const report =
  document.getElementById("report");

const newEvaluationButton =
  document.getElementById("newEvaluationButton");


let currentFile = null;


selectFileButton.addEventListener(
  "click",
  () => {
    fileInput.click();
  }
);


fileInput.addEventListener(
  "change",
  () => {

    const file =
      fileInput.files[0];

    if (!file) {
      return;
    }

    if (
      !file.name
        .toLowerCase()
        .endsWith(".fdx")
    ) {
      showError(
        "Please select a valid .fdx screenplay file."
      );

      return;
    }

    clearError();

    currentFile = file;

    selectedFile.textContent =
      `${file.name} • ${formatFileSize(file.size)}`;

    evaluateButton.disabled = false;
  }
);


evaluateButton.addEventListener(
  "click",
  async () => {

    if (!currentFile) {
      return;
    }

    resetReport();
    clearError();

    evaluateButton.disabled = true;

    showStatus(
      "Uploading screenplay...",
      "Submitting your Final Draft file to the evaluation pipeline."
    );

    try {

      const uploadResponse =
        await fetch(
          `${API_BASE}/scripts`,
          {
            method: "POST",

            headers: {
              "Content-Type":
                "application/octet-stream",

              "x-file-name":
                currentFile.name,
            },

            body: currentFile,
          }
        );


      if (!uploadResponse.ok) {
        throw new Error(
          `Upload failed with status ${uploadResponse.status}`
        );
      }


      const uploadResult =
        await uploadResponse.json();


      if (!uploadResult.evaluation_id) {
        throw new Error(
          "The API did not return an evaluation ID."
        );
      }


      showStatus(
        "Analysing screenplay...",
        "The script is being converted, evaluated by Amazon Bedrock and scored."
      );


      const evaluation =
        await pollForEvaluation(
          uploadResult.evaluation_id
        );


      hideStatus();

      renderReport(
        evaluation
      );

    } catch (error) {

      console.error(error);

      hideStatus();

      showError(
        error.message ||
        "Something went wrong while evaluating the screenplay."
      );

      evaluateButton.disabled = false;
    }
  }
);


newEvaluationButton.addEventListener(
  "click",
  () => {

    currentFile = null;

    fileInput.value = "";

    selectedFile.textContent = "";

    evaluateButton.disabled = true;

    report.classList.add("hidden");

    clearError();

    window.scrollTo({
      top: 0,
      behavior: "smooth",
    });
  }
);


async function pollForEvaluation(
  evaluationId
) {

  const maxAttempts = 90;

  for (
    let attempt = 1;
    attempt <= maxAttempts;
    attempt++
  ) {

    statusMessage.textContent =
      `Processing screenplay • check ${attempt}/${maxAttempts}`;


    const response =
      await fetch(
        `${API_BASE}/evaluations/${encodeURIComponent(
          evaluationId
        )}`
      );


    if (
      response.status !== 200 &&
      response.status !== 202
    ) {
      throw new Error(
        `Unable to retrieve evaluation (${response.status}).`
      );
    }


    const result =
      await response.json();


    if (
      result.status === "complete" &&
      result.evaluation
    ) {
      return result.evaluation;
    }


    await wait(
      2000
    );
  }


  throw new Error(
    "The evaluation is taking longer than expected. Please try again shortly."
  );
}


function renderReport(
  evaluation
) {

  document.getElementById(
    "overallScore"
  ).textContent =
    evaluation.overall_score ?? "-";


  document.getElementById(
    "summary"
  ).textContent =
    evaluation.summary || "";


  const categories = [
    {
      key:
        "plot_structure_and_pacing",

      title:
        "Plot Structure & Pacing",
    },

    {
      key:
        "character_development_and_motivations",

      title:
        "Character Development & Motivations",
    },

    {
      key:
        "dialogue_and_interactions",

      title:
        "Dialogue & Interactions",
    },

    {
      key:
        "subplots_and_themes",

      title:
        "Subplots & Themes",
    },

    {
      key:
        "originality_and_creativity",

      title:
        "Originality & Creativity",
    },
  ];


  const categoryGrid =
    document.getElementById(
      "categoryGrid"
    );


  categoryGrid.innerHTML = "";


  categories.forEach(
    ({ key, title }) => {

      const category =
        evaluation[key] || {};


      const card =
        document.createElement(
          "article"
        );


      card.className =
        "category-card";


      card.innerHTML = `
        <div class="category-heading">

          <h3>
            ${escapeHtml(title)}
          </h3>

          <div class="category-score">
            ${escapeHtml(
              category.score ?? "-"
            )}/10
          </div>

        </div>

        <h4 class="strength-heading">
          Strengths
        </h4>

        ${renderList(
          category.strengths
        )}

        <h4 class="weakness-heading">
          Improvements
        </h4>

        ${renderList(
          category.weaknesses
        )}

        <p class="category-analysis">
          ${escapeHtml(
            category.analysis || ""
          )}
        </p>
      `;


      categoryGrid.appendChild(
        card
      );
    }
  );


  populateList(
    "topStrengths",
    evaluation.top_strengths
  );


  populateList(
    "priorityImprovements",
    evaluation.priority_improvements
  );


  document.getElementById(
    "recommendation"
  ).textContent =
    evaluation.recommendation || "";


  report.classList.remove(
    "hidden"
  );


  report.scrollIntoView({
    behavior: "smooth",
    block: "start",
  });
}


function populateList(
  elementId,
  items
) {

  const element =
    document.getElementById(
      elementId
    );


  element.innerHTML = "";


  (items || []).forEach(
    (item) => {

      const li =
        document.createElement(
          "li"
        );

      li.textContent =
        item;

      element.appendChild(
        li
      );
    }
  );
}


function renderList(
  items
) {

  const values =
    items || [];


  if (!values.length) {
    return "<p>None provided.</p>";
  }


  return `
    <ul>
      ${values
        .map(
          (item) =>
            `<li>${escapeHtml(item)}</li>`
        )
        .join("")}
    </ul>
  `;
}


function showStatus(
  title,
  message
) {

  statusTitle.textContent =
    title;

  statusMessage.textContent =
    message;

  statusBox.classList.remove(
    "hidden"
  );
}


function hideStatus() {

  statusBox.classList.add(
    "hidden"
  );
}


function showError(
  message
) {

  errorBox.textContent =
    message;

  errorBox.classList.remove(
    "hidden"
  );
}


function clearError() {

  errorBox.textContent = "";

  errorBox.classList.add(
    "hidden"
  );
}


function resetReport() {

  report.classList.add(
    "hidden"
  );
}


function wait(
  milliseconds
) {

  return new Promise(
    (resolve) =>
      setTimeout(
        resolve,
        milliseconds
      )
  );
}


function formatFileSize(
  bytes
) {

  if (
    bytes < 1024
  ) {
    return `${bytes} B`;
  }


  const kilobytes =
    bytes / 1024;


  if (
    kilobytes < 1024
  ) {
    return `${kilobytes.toFixed(1)} KB`;
  }


  const megabytes =
    kilobytes / 1024;


  return `${megabytes.toFixed(1)} MB`;
}


function escapeHtml(
  value
) {

  const div =
    document.createElement(
      "div"
    );

  div.textContent =
    String(value);

  return div.innerHTML;
}