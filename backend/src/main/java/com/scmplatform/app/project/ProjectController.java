package com.scmplatform.app.project;

import com.scmplatform.app.common.AccessDeniedCustomException;
import com.scmplatform.app.common.ResourceNotFoundException;
import com.scmplatform.app.security.AuthenticatedUser;
import com.scmplatform.app.user.User;
import com.scmplatform.app.user.UserRepository;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/projects")
public class ProjectController {

    private final ProjectRepository projectRepository;
    private final UserRepository userRepository;

    public ProjectController(ProjectRepository projectRepository, UserRepository userRepository) {
        this.projectRepository = projectRepository;
        this.userRepository = userRepository;
    }

    public record CreateProjectRequest(@NotBlank String name, String description) {}
    public record ProjectResponse(String id, String name, String description, String ownerId, Instant createdAt, Instant updatedAt) {
        static ProjectResponse from(Project p) {
            return new ProjectResponse(p.getId().toString(), p.getName(), p.getDescription(),
                    p.getOwner().getId().toString(), p.getCreatedAt(), p.getUpdatedAt());
        }
    }

    @GetMapping
    public List<ProjectResponse> list(@AuthenticationPrincipal AuthenticatedUser principal) {
        return projectRepository.findByOwnerId(principal.id()).stream().map(ProjectResponse::from).toList();
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public ProjectResponse create(@AuthenticationPrincipal AuthenticatedUser principal,
                                   @Valid @RequestBody CreateProjectRequest request) {
        User owner = userRepository.findById(principal.id())
                .orElseThrow(() -> new ResourceNotFoundException("User not found"));
        Project project = new Project();
        project.setName(request.name());
        project.setDescription(request.description());
        project.setOwner(owner);
        return ProjectResponse.from(projectRepository.save(project));
    }

    @GetMapping("/{id}")
    public ProjectResponse get(@AuthenticationPrincipal AuthenticatedUser principal, @PathVariable UUID id) {
        Project project = projectRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Project not found: " + id));
        if (!project.getOwner().getId().equals(principal.id())) {
            throw new AccessDeniedCustomException("Not a member of this project");
        }
        return ProjectResponse.from(project);
    }
}
