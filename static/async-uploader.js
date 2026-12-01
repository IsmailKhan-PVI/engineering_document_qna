/**
 * Async Upload Client for RAG Application
 * 
 * This module provides utilities for uploading PDFs asynchronously
 * and tracking job progress without blocking the UI.
 * 
 * Usage:
 *   const uploader = new AsyncUploader();
 *   const jobId = await uploader.uploadFile(file);
 *   const status = await uploader.checkStatus(jobId);
 */

class AsyncUploader {
  constructor(baseUrl = '') {
    this.baseUrl = baseUrl || '';
    this.pollIntervals = new Map();
  }

  /**
   * Upload a PDF file asynchronously
   * @param {File} file - PDF file to upload
   * @returns {Promise<string>} Job ID
   */
  async uploadFile(file) {
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      throw new Error('Only PDF files are supported');
    }

    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${this.baseUrl}/upload-async`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'Upload failed');
    }

    const data = await response.json();
    return data.job_id;
  }

  /**
   * Check the status of a job
   * @param {string} jobId - Job ID
   * @returns {Promise<Object>} Job status object
   */
  async checkStatus(jobId) {
    const response = await fetch(`${this.baseUrl}/job/${jobId}`);

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'Status check failed');
    }

    return await response.json();
  }

  /**
   * Poll job status until completion
   * @param {string} jobId - Job ID
   * @param {Function} onStatusChange - Callback for status updates
   * @param {number} pollInterval - Poll interval in ms (default 2000)
   * @returns {Promise<Object>} Final job status
   */
  async pollUntilComplete(jobId, onStatusChange = null, pollInterval = 2000) {
    return new Promise((resolve, reject) => {
      let lastStatus = null;

      const poll = async () => {
        try {
          const status = await this.checkStatus(jobId);

          // Call callback if status changed
          if (onStatusChange && status.status !== lastStatus) {
            onStatusChange(status);
            lastStatus = status.status;
          }

          if (status.status === 'completed') {
            this.pollIntervals.delete(jobId);
            resolve(status);
          } else if (status.status === 'failed') {
            this.pollIntervals.delete(jobId);
            reject(new Error(status.error || 'Job failed'));
          }
          // Continue polling if still pending or running
        } catch (error) {
          this.pollIntervals.delete(jobId);
          reject(error);
        }
      };

      // Start polling
      poll(); // Poll immediately
      const intervalId = setInterval(poll, pollInterval);
      this.pollIntervals.set(jobId, intervalId);
    });
  }

  /**
   * Stop polling for a job
   * @param {string} jobId - Job ID
   */
  stopPolling(jobId) {
    if (this.pollIntervals.has(jobId)) {
      clearInterval(this.pollIntervals.get(jobId));
      this.pollIntervals.delete(jobId);
    }
  }

  /**
   * Cancel a job
   * @param {string} jobId - Job ID
   * @returns {Promise<boolean>} True if cancelled
   */
  async cancelJob(jobId) {
    this.stopPolling(jobId);

    const response = await fetch(`${this.baseUrl}/job/${jobId}/cancel`, {
      method: 'POST',
    });

    if (!response.ok) {
      throw new Error('Cancel request failed');
    }

    const data = await response.json();
    return data.cancelled;
  }

  /**
   * Upload and wait for completion
   * @param {File} file - PDF file
   * @param {Function} onStatusChange - Status callback
   * @returns {Promise<Object>} Final result
   */
  async uploadAndWait(file, onStatusChange = null) {
    console.log(`Starting upload of ${file.name}...`);
    
    // Step 1: Upload asynchronously
    const jobId = await this.uploadFile(file);
    console.log(`Upload submitted. Job ID: ${jobId}`);
    
    if (onStatusChange) {
      onStatusChange({ status: 'pending', message: 'Upload queued...' });
    }
    
    // Step 2: Poll until completion
    try {
      const result = await this.pollUntilComplete(jobId, onStatusChange);
      console.log('Upload completed successfully', result);
      return result;
    } catch (error) {
      console.error('Upload failed:', error);
      throw error;
    }
  }
}

/**
 * Example HTML integration with progress display
 */
function createUploadForm() {
  const html = `
    <div id="upload-container">
      <form id="uploadForm">
        <input type="file" id="fileInput" accept=".pdf" required>
        <button type="submit">Upload PDF</button>
      </form>

      <div id="uploadProgress" style="display: none; margin-top: 20px;">
        <div id="progressBar" style="width: 100%; background: #ddd; border-radius: 4px; overflow: hidden;">
          <div id="progressFill" style="width: 0%; background: #4CAF50; height: 30px; transition: width 0.3s;"></div>
        </div>
        <p id="progressText" style="margin-top: 10px;"></p>
        <button type="button" id="cancelBtn" onclick="cancelUpload()">Cancel</button>
      </div>

      <div id="uploadResult" style="display: none; margin-top: 20px;">
        <h3 id="resultTitle"></h3>
        <pre id="resultDetails"></pre>
      </div>
    </div>

    <script>
      const uploader = new AsyncUploader();
      let currentJobId = null;

      document.getElementById('uploadForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const file = document.getElementById('fileInput').files[0];
        
        document.getElementById('uploadForm').style.display = 'none';
        document.getElementById('uploadProgress').style.display = 'block';
        document.getElementById('uploadResult').style.display = 'none';

        try {
          const result = await uploader.uploadAndWait(file, updateProgress);
          showSuccess(result);
        } catch (error) {
          showError(error.message);
        }
      });

      function updateProgress(status) {
        currentJobId = status.job_id;
        const statusText = status.status.toUpperCase();
        document.getElementById('progressText').textContent = `Status: ${statusText}`;

        const widths = {
          'pending': 20,
          'running': 50,
          'completed': 100,
          'failed': 0,
        };
        
        document.getElementById('progressFill').style.width = (widths[status.status] || 20) + '%';

        if (status.status === 'running' && status.started_at) {
          document.getElementById('progressText').textContent += ' (processing chunks)';
        }
      }

      function showSuccess(result) {
        document.getElementById('uploadProgress').style.display = 'none';
        document.getElementById('uploadResult').style.display = 'block';
        document.getElementById('resultTitle').textContent = '✅ Upload Successful!';
        document.getElementById('resultDetails').textContent = JSON.stringify(result.result, null, 2);
      }

      function showError(message) {
        document.getElementById('uploadProgress').style.display = 'none';
        document.getElementById('uploadResult').style.display = 'block';
        document.getElementById('resultTitle').textContent = '❌ Upload Failed';
        document.getElementById('resultDetails').textContent = message;
      }

      function cancelUpload() {
        if (currentJobId) {
          uploader.cancelJob(currentJobId);
          document.getElementById('uploadProgress').style.display = 'none';
          document.getElementById('uploadForm').style.display = 'block';
          currentJobId = null;
        }
      }
    </script>
  `;

  document.body.insertAdjacentHTML('beforeend', html);
}
