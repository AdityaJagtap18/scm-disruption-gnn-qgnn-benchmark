package com.scmplatform.app.project;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;
import java.util.UUID;

public interface ProjectRepository extends JpaRepository<Project, UUID> {
    List<Project> findByOwnerId(UUID ownerId);

    @Query("select distinct p from Project p left join ProjectMember m on m.project = p "
            + "where p.owner.id = :userId or m.user.id = :userId")
    List<Project> findAccessibleByUserId(@Param("userId") UUID userId);
}
