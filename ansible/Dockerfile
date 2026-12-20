# Ansible control node, so the playbook also runs from Windows, where Ansible
# itself is not supported. It reaches the containers through the Docker socket.
FROM docker:29-cli AS docker-cli

FROM python:3.12-slim
RUN pip install --no-cache-dir "ansible-core>=2.18,<2.21" \
    && ansible-galaxy collection install community.docker
COPY --from=docker-cli /usr/local/bin/docker /usr/local/bin/docker
WORKDIR /ansible
ENV ANSIBLE_CONFIG=/ansible/ansible.cfg
COPY ansible.cfg inventory.ini install_monitoring.yml ./
ENTRYPOINT ["ansible-playbook"]
CMD ["install_monitoring.yml"]
