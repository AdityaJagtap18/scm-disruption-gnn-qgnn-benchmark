package com.scmplatform.app.project;

import com.scmplatform.app.common.AccessDeniedCustomException;
import com.scmplatform.app.common.ResourceNotFoundException;
import org.springframework.stereotype.Service;

import java.util.Optional;
import java.util.UUID;

/**
 * Single place that decides whether a user may read/write a project --
 * the owner, or anyone with a project_members row for it (real
 * cross-persona sharing; see ProjectController's member-management
 * endpoints). Every controller that used to check
 * `project.getOwner().getId().equals(requesterId)` directly now goes
 * through here instead, so "shared" actually means shared everywhere
 * (datasets, models, explainability), not just in ProjectController.
 *
 * A "viewer" member may read but not write -- requireAccess allows both
 * roles (and the owner); requireWriteAccess additionally rejects viewers.
 * The owner and "editor" members always have write access.
 */
@Service
public class ProjectAccessService {

    public static final String ROLE_VIEWER = "viewer";

    private final ProjectRepository projectRepository;
    private final ProjectMemberRepository projectMemberRepository;

    public ProjectAccessService(ProjectRepository projectRepository, ProjectMemberRepository projectMemberRepository) {
        this.projectRepository = projectRepository;
        this.projectMemberRepository = projectMemberRepository;
    }

    public Project requireAccess(UUID projectId, UUID userId) {
        Project project = projectRepository.findById(projectId)
                .orElseThrow(() -> new ResourceNotFoundException("Project not found: " + projectId));
        if (project.getOwner().getId().equals(userId)) {
            return project;
        }
        if (projectMemberRepository.existsByProjectIdAndUserId(projectId, userId)) {
            return project;
        }
        throw new AccessDeniedCustomException("Not a member of this project");
    }

    public Project requireWriteAccess(UUID projectId, UUID userId) {
        Project project = projectRepository.findById(projectId)
                .orElseThrow(() -> new ResourceNotFoundException("Project not found: " + projectId));
        if (project.getOwner().getId().equals(userId)) {
            return project;
        }
        Optional<ProjectMember> membership = projectMemberRepository.findByProjectIdAndUserId(projectId, userId);
        if (membership.isEmpty()) {
            throw new AccessDeniedCustomException("Not a member of this project");
        }
        if (ROLE_VIEWER.equals(membership.get().getRole())) {
            throw new AccessDeniedCustomException("Viewers have read-only access to this project");
        }
        return project;
    }

    public Project requireOwner(UUID projectId, UUID userId) {
        Project project = projectRepository.findById(projectId)
                .orElseThrow(() -> new ResourceNotFoundException("Project not found: " + projectId));
        if (!project.getOwner().getId().equals(userId)) {
            throw new AccessDeniedCustomException("Only the project owner can manage membership");
        }
        return project;
    }
}
