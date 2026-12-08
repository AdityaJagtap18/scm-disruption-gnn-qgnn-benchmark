package com.scmplatform.app.job;

import com.scmplatform.app.common.ResourceNotFoundException;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

import java.time.Instant;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import java.util.concurrent.Executors;

@RestController
@RequestMapping("/api/v1/jobs")
public class JobController {

    private static final long SSE_TIMEOUT_MS = 10 * 60 * 1000L; // 10 minutes
    private static final long POLL_INTERVAL_MS = 1500L;

    private final JobRepository jobRepository;
    // Java 17 target: a cached thread pool, not a virtual-thread-per-task
    // executor (that needs JDK 21+). Revisit if/when the project upgrades.
    private final java.util.concurrent.ExecutorService sseExecutor = Executors.newCachedThreadPool();

    public JobController(JobRepository jobRepository) {
        this.jobRepository = jobRepository;
    }

    public record JobResponse(String id, String jobType, String status, short progressPct,
                               Map<String, Object> payload, Map<String, Object> result, String errorMessage,
                               Instant createdAt, Instant startedAt, Instant finishedAt) {
        static JobResponse from(Job j) {
            return new JobResponse(j.getId().toString(), j.getJobType(), j.getStatus().name(), j.getProgressPct(),
                    j.getPayload(), j.getResult(), j.getErrorMessage(), j.getCreatedAt(), j.getStartedAt(), j.getFinishedAt());
        }
    }

    @GetMapping("/{id}")
    public JobResponse get(@PathVariable UUID id) {
        Job job = jobRepository.findById(id).orElseThrow(() -> new ResourceNotFoundException("Job not found: " + id));
        return JobResponse.from(job);
    }

    /**
     * SSE relay of job progress. Jobs are updated in Postgres by the Python
     * runtime / Celery workers via the backend's internal job-update API
     * (see python-runtime/app, not yet wired as of this increment); this
     * endpoint polls that same row and emits a "job-update" event whenever
     * status or progress changes, until the job reaches a terminal state or
     * the connection times out. A later increment can replace the poll with
     * a push (e.g. Postgres LISTEN/NOTIFY or a Redis pub/sub channel the
     * workers publish to) without changing this endpoint's contract.
     */
    @GetMapping(path = "/{id}/events", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public SseEmitter events(@PathVariable UUID id) {
        if (!jobRepository.existsById(id)) {
            throw new ResourceNotFoundException("Job not found: " + id);
        }
        SseEmitter emitter = new SseEmitter(SSE_TIMEOUT_MS);
        sseExecutor.submit(() -> pollLoop(id, emitter));
        return emitter;
    }

    private record JobSnapshot(JobStatus status, short progressPct) {}

    private void pollLoop(UUID jobId, SseEmitter emitter) {
        JobSnapshot lastSent = null;
        Instant deadline = Instant.now().plusMillis(SSE_TIMEOUT_MS);
        try {
            while (Instant.now().isBefore(deadline)) {
                Job job = jobRepository.findById(jobId).orElse(null);
                if (job == null) {
                    emitter.completeWithError(new ResourceNotFoundException("Job not found: " + jobId));
                    return;
                }
                JobSnapshot current = new JobSnapshot(job.getStatus(), job.getProgressPct());
                if (!Objects.equals(current, lastSent)) {
                    emitter.send(SseEmitter.event().name("job-update").data(JobResponse.from(job)));
                    lastSent = current;
                }
                boolean terminal = job.getStatus() == JobStatus.completed
                        || job.getStatus() == JobStatus.failed
                        || job.getStatus() == JobStatus.cancelled;
                if (terminal) {
                    emitter.complete();
                    return;
                }
                Thread.sleep(POLL_INTERVAL_MS);
            }
            emitter.complete();
        } catch (Exception ex) {
            emitter.completeWithError(ex);
        }
    }
}
